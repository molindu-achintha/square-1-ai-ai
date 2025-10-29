from typing import Dict, List, Any
try:
    from sentence_transformers import SentenceTransformer
except Exception:
    SentenceTransformer = None  # type: ignore

try:
    import numpy as np
except Exception:
    np = None  # type: ignore
import math


def _cosine_sim(a: any, b: any) -> float:
    try:
        if a is None or b is None:
            return 0.0
        if np is not None:
            denom = (np.linalg.norm(a) * np.linalg.norm(b))
            if denom == 0:
                return 0.0
            return float(np.dot(a, b) / denom)
        else:
            # treat a and b as sequences
            a_list = list(a)
            b_list = list(b)
            denom = math.sqrt(sum(x*x for x in a_list)) * math.sqrt(sum(x*x for x in b_list))
            if denom == 0:
                return 0.0
            return float(sum(x*y for x, y in zip(a_list, b_list)) / denom)
    except Exception:
        return 0.0


class GradingAgent:
    """Semantic grading agent using sentence-transformers.

    This agent compares a provided model answer (schema/expected answer)
    with a user's answer and returns:
      - marks_obtained (float)
      - feedback (string)
      - correct_points (list of matched model snippets)
      - incorrect_points (list of user snippets that don't match)
      - missing_points (list of important model snippets missing)

    The grading is simple and deterministic: we split the model answer into
    sentences (or chunks), compute embeddings, and check similarity to the
    user's answer. Marks are proportional to the portion of model chunks
    that are matched above a similarity threshold.
    """

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        # lazy/cautious initialization: sentence-transformers may not be
        # installed in all environments (tests or lightweight runs). If
        # unavailable, self.embedder will be None and a token-overlap
        # heuristic will be used instead.
        if SentenceTransformer is None:
            self.embedder = None
        else:
            try:
                self.embedder = SentenceTransformer(model_name)
            except Exception:
                try:
                    self.embedder = SentenceTransformer("all-MiniLM-L6-v2")
                except Exception:
                    self.embedder = None

    def _chunk_text(self, text: str) -> List[str]:
        # naive sentence splitting; keep chunks reasonably sized
        if not text or not text.strip():
            return []
        # split on sentence terminators, preserve short pieces
        import re
        parts = re.split(r"(?<=[.!?])\\s+", text.strip())
        # fallback: if only one long chunk, try splitting by commas
        if len(parts) == 1 and len(parts[0]) > 400:
            parts = [p.strip() for p in parts[0].split(",") if p.strip()]
        return [p.strip() for p in parts if p.strip()]

    def perform_semantic_analysis(self, model_answer: str, user_answer: str, top_k: int = 3) -> Dict[str, Any]:
        model_chunks = self._chunk_text(model_answer)
        user_chunks = self._chunk_text(user_answer)

        if not model_chunks:
            return {
                "total_model_chunks": 0,
                "total_user_chunks": len(user_chunks),
                "matches": [],
                "coverage": 0.0,
                "average_similarity": 0.0
            }

        # If embedder is not available in the environment, skip semantic analysis
        # and return an empty analysis so the caller falls back to token overlap.
        if not getattr(self, "embedder", None):
            return {
                "total_model_chunks": 0,
                "total_user_chunks": len(user_chunks),
                "matches": [],
                "coverage": 0.0,
                "average_similarity": 0.0
            }

        # embed model chunks and whole user answer for coarse matching
        model_embs = self.embedder.encode(model_chunks, convert_to_numpy=True)
        user_embs = self.embedder.encode(user_chunks or [user_answer], convert_to_numpy=True)
        user_whole_emb = self.embedder.encode([user_answer], convert_to_numpy=True)[0]

        matches = []
        total_sim = 0.0
        matched_count = 0

        for i, m_emb in enumerate(model_embs):
            # compare model chunk to whole answer and to individual user chunks
            sim_whole = _cosine_sim(m_emb, user_whole_emb)

            # also compute best similarity against individual user chunks
            sims = [_cosine_sim(m_emb, u_emb) for u_emb in user_embs]
            best_idx = int(np.argmax(sims)) if sims else 0
            best_sim = float(max(sims)) if sims else 0.0

            # choose the stronger signal between whole-answer and best-chunk
            chosen_sim = max(sim_whole, best_sim)
            total_sim += chosen_sim

            # consider it a match if similarity passes threshold
            is_match = chosen_sim >= 0.55
            if is_match:
                matched_count += 1

            matches.append({
                "model_chunk": model_chunks[i],
                "best_user_chunk": (user_chunks[best_idx] if user_chunks else user_answer),
                "similarity": chosen_sim,
                "matched": is_match
            })

        coverage = matched_count / len(model_chunks)
        avg_similarity = total_sim / len(model_chunks)

        return {
            "total_model_chunks": len(model_chunks),
            "total_user_chunks": len(user_chunks),
            "matches": matches,
            "coverage": coverage,
            "average_similarity": avg_similarity
        }

    def grade_answer(self, question: str, model_answer: str, user_answer: str, max_marks: int) -> Dict:
        # Defensive defaults
        max_marks = int(max_marks or 10)

        try:
            analysis = self.perform_semantic_analysis(model_answer or "", user_answer or "")

            if analysis["total_model_chunks"] == 0:
                # fallback to simple token overlap
                model_tokens = set(w.lower().strip(".,!?()[]") for w in (model_answer or "").split())
                user_tokens = set(w.lower().strip(".,!?()[]") for w in (user_answer or "").split())
                common = model_tokens.intersection(user_tokens)
                coverage = len(common) / max(1, len(model_tokens)) if model_tokens else 0.0
                marks = round(coverage * max_marks, 2)
                feedback = f"Your answer covered approximately {coverage*100:.1f}% of the key points (token overlap)."
                return {
                    "marks_obtained": marks,
                    "feedback": feedback,
                    "correct_points": list(common)[:8],
                    "incorrect_points": [],
                    "missing_points": list(model_tokens - common)[:8]
                }

            coverage = analysis["coverage"]
            marks = round(coverage * max_marks, 2)

            # build points lists
            correct_points = [m["model_chunk"] for m in analysis["matches"] if m["matched"]][:8]
            missing_points = [m["model_chunk"] for m in analysis["matches"] if not m["matched"]][:8]
            incorrect_points = []

            # Optionally include user chunks that don't map to model points
            # (user chunks with very low similarity vs any model chunk)
            # compute user chunk similarities to model chunks
            user_chunks = self._chunk_text(user_answer)
            if user_chunks:
                u_embs = self.embedder.encode(user_chunks, convert_to_numpy=True)
                for ui, u_emb in enumerate(u_embs):
                    sims = [ _cosine_sim(u_emb, me) for me in self.embedder.encode([m["model_chunk"] for m in analysis["matches"]], convert_to_numpy=True) ]
                    if sims and max(sims) < 0.35:
                        incorrect_points.append(user_chunks[ui])

            # Prepare feedback text
            status = "correct" if marks >= (0.5 * max_marks) else "wrong"
            feedback_lines = [f"Score: {marks}/{max_marks} — Status: {status}."]
            feedback_lines.append(f"Coverage: {coverage*100:.1f}% of expected points; avg similarity {analysis['average_similarity']:.2f}.")

            if correct_points:
                feedback_lines.append("Matched points from the model answer:")
                for p in correct_points:
                    feedback_lines.append(f"- {p}")

            if missing_points:
                feedback_lines.append("Missing or weakly explained points:")
                for p in missing_points:
                    feedback_lines.append(f"- {p}")

            if incorrect_points:
                feedback_lines.append("User answer statements that don't match the model answer:")
                for p in incorrect_points[:8]:
                    feedback_lines.append(f"- {p}")

            feedback = "\n".join(feedback_lines)

            # add explicit status for consumers
            result = {
                "marks_obtained": float(min(max_marks, marks)),
                "feedback": feedback,
                "correct_points": correct_points,
                "incorrect_points": incorrect_points,
                "missing_points": missing_points,
                "semantic_analysis": {
                    "coverage_percentage": coverage * 100,
                    "average_similarity": analysis["average_similarity"],
                    "matches_found": sum(1 for m in analysis["matches"] if m["matched"]) 
                },
                "status": status
            }
            return result

        except Exception as e:
            return {
                "marks_obtained": 0,
                "feedback": f"Error during grading: {str(e)}",
                "correct_points": [],
                "incorrect_points": [],
                "missing_points": []
            }
