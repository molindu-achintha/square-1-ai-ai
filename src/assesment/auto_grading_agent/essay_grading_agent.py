from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.output_parsers import StructuredOutputParser, ResponseSchema
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.agents import initialize_agent, Tool, AgentType
from langchain.memory import ConversationBufferMemory
import numpy as np
import logging
from uuid import uuid4
import json
from app.config import settings

class GradingAgent:
    def __init__(self):
        # Initialize Gemini Flash model via LangChain
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.3,
            convert_system_message_to_human=True
        )
        
        # Initialize embeddings for semantic search via LangChain
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        
        # Text splitter for breaking down answers
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=200,
            chunk_overlap=50,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""]
        )
        # Matching configuration
        self.match_threshold = 0.60  # similarity threshold to consider a model chunk matched
        self.top_k = 3  # number of top matches to return per user chunk

        # Logger
        self.logger = logging.getLogger(__name__)
        if not self.logger.handlers:
            logging.basicConfig(level=logging.INFO)
        
        # Define output parser for structured grading results
        self.response_schemas = [
            ResponseSchema(name="marks_obtained", description="Marks awarded (float between 0 and max_marks)"),
            ResponseSchema(name="feedback", description="Detailed feedback explaining the grade"),
            ResponseSchema(name="correct_points", description="List of correct points in the user's answer"),
            ResponseSchema(name="incorrect_points", description="List of incorrect or poorly explained points"),
            ResponseSchema(name="missing_points", description="List of important points missing from the answer")
        ]
        self.output_parser = StructuredOutputParser.from_response_schemas(self.response_schemas)
        
    def perform_semantic_search(self, model_answer: str, user_answer: str) -> dict:
        """
        Perform semantic matching using embeddings + cosine similarity.

        This avoids creating temporary vectorstore collections and is
        deterministic and faster for small texts.
        """
        # model_answer can be either a full string or a pre-computed list of keypoints.
        if isinstance(model_answer, list):
            model_chunks = [c.strip() for c in model_answer if c and c.strip()]
        else:
            model_chunks = [c for c in self.text_splitter.split_text(model_answer) if c.strip()]
        user_chunks = [c for c in self.text_splitter.split_text(user_answer) if c.strip()]

        if not model_chunks or not user_chunks:
            self.logger.debug("Empty model or user chunks -> skipping semantic search")
            return {
                'total_user_chunks': len(user_chunks),
                'total_model_chunks': len(model_chunks),
                'semantic_matches': [],
                'coverage_percentage': 0.0,
                'average_similarity': 0.0
            }

        # Compute embeddings for chunks
        try:
            model_embs = np.array(self.embeddings.embed_documents(model_chunks))
            user_embs = np.array(self.embeddings.embed_documents(user_chunks))
        except Exception as e:
            self.logger.exception("Embedding error: %s", e)
            return {
                'total_user_chunks': len(user_chunks),
                'total_model_chunks': len(model_chunks),
                'semantic_matches': [],
                'coverage_percentage': 0.0,
                'average_similarity': 0.0
            }

        # Normalize embeddings
        def _norm_rows(mat: np.ndarray) -> np.ndarray:
            norms = np.linalg.norm(mat, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            return mat / norms

        model_embs = _norm_rows(model_embs)
        user_embs = _norm_rows(user_embs)

        # Cosine similarity matrix: user x model
        sim_matrix = user_embs.dot(model_embs.T)

        semantic_matches = []
        total_best_similarity = 0.0
        matched_model_indices = set()

        for ui, user_chunk in enumerate(user_chunks):
            sims = sim_matrix[ui]
            # get top k indices and scores
            top_k = min(self.top_k, sims.shape[0])
            top_idx = np.argsort(-sims)[:top_k]
            top_scores = [float(sims[i]) for i in top_idx]

            # record which model chunks exceeded threshold
            for i, score in zip(top_idx, top_scores):
                if score >= self.match_threshold:
                    matched_model_indices.add(int(i))

            best_score = float(np.max(sims)) if sims.size else 0.0
            total_best_similarity += best_score

            semantic_matches.append({
                'user_chunk': user_chunk,
                'matched_chunks': [model_chunks[int(i)] for i in top_idx],
                'similarity_scores': top_scores,
                'best_score': best_score
            })

        coverage_percentage = (len(matched_model_indices) / len(model_chunks)) * 100.0
        average_similarity = total_best_similarity / len(user_chunks)

        return {
            'total_user_chunks': len(user_chunks),
            'total_model_chunks': len(model_chunks),
            'semantic_matches': semantic_matches,
            'coverage_percentage': coverage_percentage,
            'average_similarity': average_similarity
        }

    def extract_keypoints(self, model_answer: str, max_points: int = 10) -> list:
        """
        Extract concise keypoints from the scheme/model answer.

        Strategy (simple, deterministic):
        - Use explicit newlines if present (one bullet per line)
        - Otherwise split into sentences and keep the most informative ones
        - Trim and deduplicate; limit to max_points
        This keeps the data we send to the LLM small and focused on the
        essential points instead of the full model answer.
        """
        if not model_answer or not model_answer.strip():
            return []

        # First try to use explicit lines/bullets
        lines = [l.strip() for l in model_answer.splitlines() if l.strip()]
        if len(lines) >= 3:
            # Clean bullets like '1.' or '-'
            cleaned = []
            for l in lines:
                # remove leading numbering/bullets
                cleaned_line = l
                if cleaned_line.lstrip().startswith(('-', '*')):
                    cleaned_line = cleaned_line.lstrip('-*').strip()
                # strip leading numbering like '1.' or '1) '
                cleaned_line = cleaned_line.lstrip()
                cleaned.append(cleaned_line)
            # dedupe while preserving order
            seen = set()
            keypoints = []
            for k in cleaned:
                if k not in seen and len(k) > 10:
                    seen.add(k)
                    keypoints.append(k)
            return keypoints[:max_points]

        # Fallback: split into sentences
        import re
        sentences = [s.strip() for s in re.split(r'(?<=[.!?;])\s+', model_answer) if s.strip()]
        # keep sentences that look substantive
        candidates = [s for s in sentences if len(s) > 20]
        # dedupe
        seen = set()
        keypoints = []
        for s in candidates:
            if s not in seen:
                seen.add(s)
                keypoints.append(s)
        # if still too long, further chunk longer sentences at commas
        final_points = []
        for s in keypoints:
            if len(final_points) >= max_points:
                break
            if len(s) > 180:
                parts = [p.strip() for p in s.split(',') if p.strip()]
                for p in parts:
                    if len(final_points) >= max_points:
                        break
                    if p not in seen and len(p) > 10:
                        final_points.append(p)
            else:
                final_points.append(s)

        return final_points[:max_points]
    
    def create_grading_chain(self) -> LLMChain:
        """
        Create a LangChain LLMChain for grading essays
        """
        format_instructions = self.output_parser.get_format_instructions()
        
    grading_template = """You are an expert English literature teacher and essay grader.
Your task is to grade student essays fairly and provide constructive feedback.

You will be given:
1. The essay question
2. A list of concise model keypoints (extracted from the ideal response)
3. The user's answer
4. Semantic search results showing how closely the user's answer aligns with the keypoints

Grading Criteria:
- Content Accuracy (40%): Correctness of facts, concepts, and understanding
- Analysis Quality (30%): Depth of literary analysis, use of examples, critical thinking
- Structure & Coherence (15%): Organization, logical flow, paragraph structure
- Language & Expression (15%): Grammar, vocabulary, clarity, writing style

Consider the semantic search results:
- Coverage percentage shows what portion of key points were addressed
- Average similarity indicates how closely the user's content matches the model keypoints
- Higher values indicate better alignment with the expected answer

QUESTION:
{question}

MODEL KEYPOINTS (only these points are provided to you):
{model_keypoints}

USER'S ANSWER:
{user_answer}

SEMANTIC SEARCH RESULTS:
- Total user chunks: {total_user_chunks}
- Total model chunks: {total_model_chunks}
- Semantic matches found: {matches_found}
- Coverage percentage: {coverage_percentage:.1f}%
- Average similarity: {average_similarity:.2f}

Detailed Semantic Matches:
{semantic_details}

MAXIMUM MARKS: {max_marks}

Please grade this answer fairly. Award partial credit for partially correct answers.
Provide specific examples from the user's answer in your feedback. Do NOT attempt to reconstruct or infer other parts of the model answer beyond the keypoints provided.

{format_instructions}
"""
        
        prompt = PromptTemplate(
            template=grading_template,
            input_variables=[
                "question", "model_keypoints", "user_answer", "max_marks",
                "total_user_chunks", "total_model_chunks", "matches_found",
                "coverage_percentage", "average_similarity", "semantic_details"
            ],
            partial_variables={"format_instructions": format_instructions}
        )
        
        chain = LLMChain(
            llm=self.llm,
            prompt=prompt,
            output_parser=self.output_parser
        )
        
        return chain
    
    def grade_answer(self, question: str, model_answer: str, user_answer: str, max_marks: int) -> dict:
        """
        Grade the user's answer using LangChain agent with semantic search
        """
        try:
            # Step 0: Extract concise keypoints from the model/scheme answer
            model_keypoints_list = self.extract_keypoints(model_answer)

            # Step 1: Perform semantic search between keypoints and user answer
            semantic_results = self.perform_semantic_search(model_keypoints_list, user_answer)

            # Build a compact string representation of keypoints to send to the LLM
            # We intentionally send only these short keypoints (not the full model answer)
            model_keypoints_str = "\n".join(f"{i+1}. {kp}" for i, kp in enumerate(model_keypoints_list))

            # Step 2: Create grading chain
            grading_chain = self.create_grading_chain()

            # Prepare semantic details for the prompt
            semantic_details = json.dumps(
                semantic_results['semantic_matches'][:5],  # Limit to first 5 matches
                indent=2
            )

            # Step 3: Run the grading chain (note: we pass model_keypoints, not the full model answer)
            result = grading_chain.invoke({
                "question": question,
                "model_keypoints": model_keypoints_str,
                "user_answer": user_answer,
                "max_marks": max_marks,
                "total_user_chunks": semantic_results['total_user_chunks'],
                "total_model_chunks": semantic_results['total_model_chunks'],
                "matches_found": len(semantic_results['semantic_matches']),
                "coverage_percentage": semantic_results['coverage_percentage'],
                "average_similarity": semantic_results['average_similarity'],
                "semantic_details": semantic_details
            })
            
            # Ensure marks don't exceed maximum
            result['marks_obtained'] = min(float(result['marks_obtained']), max_marks)
            
            # Add semantic analysis to result
            result['semantic_analysis'] = {
                'coverage_percentage': semantic_results['coverage_percentage'],
                'average_similarity': semantic_results['average_similarity'],
                'matches_found': len(semantic_results['semantic_matches'])
            }
            
            return result
            
        except Exception as e:
            # Fallback error handling
            return {
                'marks_obtained': 0,
                'feedback': f"Error in grading: {str(e)}. Please try again or contact support.",
                'correct_points': [],
                'incorrect_points': ["Unable to complete grading due to an error"],
                'missing_points': [],
                'semantic_analysis': {
                    'coverage_percentage': 0,
                    'average_similarity': 0,
                    'matches_found': 0
                }
            }
    
    def create_agent_with_tools(self):
        """
        Create a LangChain agent with tools for more complex grading scenarios
        This is an advanced feature that can be extended
        """
        # Define tools for the agent
        tools = [
            Tool(
                name="SemanticSearch",
                func=lambda x: self.perform_semantic_search(x.split("|")[0], x.split("|")[1]),
                description="Performs semantic search between model answer and user answer. Input format: 'model_answer|user_answer'"
            ),
            Tool(
                name="GradeEssay",
                func=lambda x: "Use the grading chain for complete evaluation",
                description="Grades an essay based on all criteria"
            )
        ]
        
        # Initialize memory for conversation
        memory = ConversationBufferMemory(memory_key="chat_history")
        
        # Create agent
        agent = initialize_agent(
            tools=tools,
            llm=self.llm,
            agent=AgentType.CONVERSATIONAL_REACT_DESCRIPTION,
            memory=memory,
            verbose=True
        )
        
        return agent