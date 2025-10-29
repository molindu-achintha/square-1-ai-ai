from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.output_parsers import StructuredOutputParser, ResponseSchema
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.agents import initialize_agent, Tool, AgentType
from langchain.memory import ConversationBufferMemory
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
        Perform semantic search using LangChain's Chroma vector store
        to find similarities between model and user answers
        """
        # Split model answer into chunks
        model_chunks = self.text_splitter.split_text(model_answer)
        
        # Create a temporary vector store with model answer
        vectorstore = Chroma.from_texts(
            texts=model_chunks,
            embedding=self.embeddings,
            collection_name="temp_grading"
        )
        
        # Split user answer into chunks
        user_chunks = self.text_splitter.split_text(user_answer)
        
        # Find semantic matches for each user chunk
        semantic_matches = []
        total_similarity = 0
        
        for user_chunk in user_chunks:
            if user_chunk.strip():
                # Perform similarity search
                results = vectorstore.similarity_search_with_score(
                    user_chunk,
                    k=min(3, len(model_chunks))
                )
                
                if results:
                    # Calculate similarity (Chroma returns distance, convert to similarity)
                    similarities = [1 / (1 + score) for _, score in results]
                    avg_similarity = sum(similarities) / len(similarities)
                    total_similarity += avg_similarity
                    
                    semantic_matches.append({
                        'user_chunk': user_chunk,
                        'matched_chunks': [doc.page_content for doc, _ in results],
                        'similarity_scores': similarities
                    })
        
        # Calculate overall coverage
        coverage_percentage = (len(semantic_matches) / len(model_chunks) * 100) if model_chunks else 0
        avg_similarity = (total_similarity / len(user_chunks)) if user_chunks else 0
        
        # Clean up vector store
        vectorstore.delete_collection()
        
        return {
            'total_user_chunks': len(user_chunks),
            'total_model_chunks': len(model_chunks),
            'semantic_matches': semantic_matches,
            'coverage_percentage': coverage_percentage,
            'average_similarity': avg_similarity
        }
    
    def create_grading_chain(self) -> LLMChain:
        """
        Create a LangChain LLMChain for grading essays
        """
        format_instructions = self.output_parser.get_format_instructions()
        
        grading_template = """You are an expert English literature teacher and essay grader. 
Your task is to grade student essays fairly and provide constructive feedback.

You will be given:
1. The essay question
2. A model answer (the ideal response)
3. The user's answer
4. Semantic search results showing how closely the user's answer aligns with the model answer

Grading Criteria:
- Content Accuracy (40%): Correctness of facts, concepts, and understanding
- Analysis Quality (30%): Depth of literary analysis, use of examples, critical thinking
- Structure & Coherence (15%): Organization, logical flow, paragraph structure
- Language & Expression (15%): Grammar, vocabulary, clarity, writing style

Consider the semantic search results:
- Coverage percentage shows what portion of key points were addressed
- Average similarity indicates how closely the user's content matches the model answer
- Higher values indicate better alignment with the expected answer

QUESTION:
{question}

MODEL ANSWER:
{model_answer}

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
Provide specific examples from the user's answer in your feedback.

{format_instructions}
"""
        
        prompt = PromptTemplate(
            template=grading_template,
            input_variables=[
                "question", "model_answer", "user_answer", "max_marks",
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
            # Step 1: Perform semantic search using LangChain
            semantic_results = self.perform_semantic_search(model_answer, user_answer)
            
            # Step 2: Create grading chain
            grading_chain = self.create_grading_chain()
            
            # Prepare semantic details for the prompt
            semantic_details = json.dumps(
                semantic_results['semantic_matches'][:5],  # Limit to first 5 matches
                indent=2
            )
            
            # Step 3: Run the grading chain
            result = grading_chain.invoke({
                "question": question,
                "model_answer": model_answer,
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