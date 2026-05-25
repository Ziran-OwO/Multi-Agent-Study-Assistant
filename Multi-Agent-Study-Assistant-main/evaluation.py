"""
Learning Effect Evaluation Module
Tracks student learning behavior and provides multi-dimensional assessment.
"""
import json
import os
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional


class LearningEvaluator:
    """Manages learning data collection, storage, and analysis."""

    def __init__(self, storage_path: str = "./learning_data.json"):
        """
        Initialize the learning evaluator.

        Args:
            storage_path (str): Path to the JSON storage file
        """
        self.storage_path = storage_path
        self.data = self._load_data()

    def _load_data(self) -> Dict:
        """Load learning data from storage file."""
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return self._init_data_structure()
        return self._init_data_structure()

    def _save_data(self):
        """Save learning data to storage file."""
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def _init_data_structure(self) -> Dict:
        """Initialize empty data structure."""
        return {
            "quiz_history": [],
            "resource_usage": [],
            "learning_sessions": [],
            "topic_mastery": {},
            "weak_points": [],
            "review_cards": [],
            "flashcards": [],
            "pomodoro_sessions": [],
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat()
        }

    def record_quiz_result(self, topic: str, difficulty: str, score: float,
                          total_questions: int, correct_answers: int,
                          time_taken: int, wrong_topics: List[str] = None):
        """
        Record a quiz result.

        Args:
            topic (str): The topic of the quiz
            difficulty (str): Difficulty level
            score (float): Score percentage (0-100)
            total_questions (int): Total number of questions
            correct_answers (int): Number of correct answers
            time_taken (int): Time taken in seconds
            wrong_topics (List[str]): Topics of wrong answers
        """
        quiz_record = {
            "timestamp": datetime.now().isoformat(),
            "topic": topic,
            "difficulty": difficulty,
            "score": score,
            "total_questions": total_questions,
            "correct_answers": correct_answers,
            "time_taken": time_taken,
            "wrong_topics": wrong_topics or []
        }

        self.data["quiz_history"].append(quiz_record)

        # Update topic mastery
        if topic not in self.data["topic_mastery"]:
            self.data["topic_mastery"][topic] = {
                "attempts": 0,
                "total_score": 0,
                "average_score": 0,
                "best_score": 0,
                "last_attempt": None
            }

        mastery = self.data["topic_mastery"][topic]
        mastery["attempts"] += 1
        mastery["total_score"] += score
        mastery["average_score"] = mastery["total_score"] / mastery["attempts"]
        mastery["best_score"] = max(mastery["best_score"], score)
        mastery["last_attempt"] = datetime.now().isoformat()

        # Update weak points
        if wrong_topics:
            for wt in wrong_topics:
                if wt not in self.data["weak_points"]:
                    self.data["weak_points"].append(wt)

        self.data["last_updated"] = datetime.now().isoformat()
        self._save_data()

    def record_resource_usage(self, resource_type: str, topic: str,
                            action: str = "viewed", duration: int = 0):
        """
        Record resource usage.

        Args:
            resource_type (str): Type of resource (document/video/quiz/code/ppt)
            topic (str): The topic of the resource
            action (str): Action taken (viewed/completed/skipped)
            duration (int): Time spent in seconds
        """
        usage_record = {
            "timestamp": datetime.now().isoformat(),
            "resource_type": resource_type,
            "topic": topic,
            "action": action,
            "duration": duration
        }

        self.data["resource_usage"].append(usage_record)
        self.data["last_updated"] = datetime.now().isoformat()
        self._save_data()

    def record_learning_session(self, topic: str, duration: int,
                              activities: List[str] = None):
        """
        Record a learning session.

        Args:
            topic (str): The topic studied
            duration (int): Duration in seconds
            activities (List[str]): Activities performed
        """
        session_record = {
            "timestamp": datetime.now().isoformat(),
            "topic": topic,
            "duration": duration,
            "activities": activities or []
        }

        self.data["learning_sessions"].append(session_record)
        self.data["last_updated"] = datetime.now().isoformat()
        self._save_data()

    def get_quiz_statistics(self, topic: str = None) -> Dict:
        """
        Get quiz statistics, optionally filtered by topic.

        Args:
            topic (str): Optional topic to filter by

        Returns:
            Dict: Quiz statistics
        """
        quizzes = self.data.get("quiz_history", [])
        if topic:
            quizzes = [q for q in quizzes if q.get("topic") == topic]
        if not quizzes:
            return {
                "total_quizzes": 0,
                "average_score": 0,
                "best_score": 0,
                "total_questions": 0,
                "total_correct": 0,
                "accuracy_rate": 0
            }

        total_score = sum(q["score"] for q in quizzes)
        total_questions = sum(q["total_questions"] for q in quizzes)
        total_correct = sum(q["correct_answers"] for q in quizzes)

        return {
            "total_quizzes": len(quizzes),
            "average_score": total_score / len(quizzes),
            "best_score": max(q["score"] for q in quizzes),
            "total_questions": total_questions,
            "total_correct": total_correct,
            "accuracy_rate": (total_correct / total_questions * 100) if total_questions > 0 else 0
        }

    def get_topic_mastery(self, topic: str = None) -> Dict:
        """
        Get topic mastery levels, optionally filtered by topic.

        Args:
            topic (str): Optional topic to filter by

        Returns:
            Dict: Topic mastery data
        """
        mastery = self.data.get("topic_mastery", {})
        if topic and topic in mastery:
            return {topic: mastery[topic]}
        return mastery

    def get_weak_points(self, topic: str = None) -> List[str]:
        """
        Get identified weak points, optionally filtered by topic.

        Args:
            topic (str): Optional topic to filter by

        Returns:
            List[str]: List of weak point topics
        """
        # weak_points are stored as plain strings, not topic-filtered
        # Return all as they are general
        return self.data.get("weak_points", [])

    def get_learning_progress(self, topic: str = None) -> Dict:
        """
        Get overall learning progress, optionally filtered by topic.

        Args:
            topic (str): Optional topic to filter by

        Returns:
            Dict: Learning progress data
        """
        sessions = self.data.get("learning_sessions", [])
        if topic:
            sessions = [s for s in sessions if s.get("topic") == topic]
        total_time = sum(s["duration"] for s in sessions)

        resource_usage = self.data.get("resource_usage", [])
        if topic:
            resource_usage = [r for r in resource_usage if r.get("topic") == topic]
        resources_completed = sum(1 for r in resource_usage if r["action"] == "completed")

        return {
            "total_sessions": len(sessions),
            "total_learning_time": total_time,
            "total_learning_time_hours": round(total_time / 3600, 2),
            "resources_viewed": len(resource_usage),
            "resources_completed": resources_completed,
            "completion_rate": (resources_completed / len(resource_usage) * 100) if resource_usage else 0
        }

    def get_recent_activity(self, days: int = 7) -> Dict:
        """
        Get recent activity within specified days.

        Args:
            days (int): Number of days to look back

        Returns:
            Dict: Recent activity data
        """
        from datetime import timedelta

        cutoff = (datetime.now() - timedelta(days=days)).isoformat()

        recent_quizzes = [q for q in self.data.get("quiz_history", [])
                         if q["timestamp"] >= cutoff]
        recent_sessions = [s for s in self.data.get("learning_sessions", [])
                         if s["timestamp"] >= cutoff]

        return {
            "recent_quizzes": len(recent_quizzes),
            "recent_sessions": len(recent_sessions),
            "recent_average_score": (
                sum(q["score"] for q in recent_quizzes) / len(recent_quizzes)
                if recent_quizzes else 0
            )
        }

    def get_evaluation_summary(self, topic: str = None) -> Dict:
        """
        Get comprehensive evaluation summary for the evaluation agent.

        Args:
            topic (str): Optional topic to filter by

        Returns:
            Dict: Complete evaluation data
        """
        return {
            "quiz_statistics": self.get_quiz_statistics(topic),
            "topic_mastery": self.get_topic_mastery(topic),
            "weak_points": self.get_weak_points(topic),
            "learning_progress": self.get_learning_progress(topic),
            "recent_activity": self.get_recent_activity()
        }

    def clear_topic_data(self, topic: str):
        """Clear all learning data for a specific topic."""
        self.data["quiz_history"] = [q for q in self.data.get("quiz_history", []) if q.get("topic") != topic]
        self.data["learning_sessions"] = [s for s in self.data.get("learning_sessions", []) if s.get("topic") != topic]
        self.data["resource_usage"] = [r for r in self.data.get("resource_usage", []) if r.get("topic") != topic]
        self.data["pomodoro_sessions"] = [p for p in self.data.get("pomodoro_sessions", []) if p.get("topic") != topic]
        if topic in self.data.get("topic_mastery", {}):
            del self.data["topic_mastery"][topic]
        self.data["last_updated"] = datetime.now().isoformat()
        self._save_data()

    # ── Spaced Repetition (间隔重复) ──

    def add_review_card(self, topic: str, question: str, answer: str,
                        explanation: str = "", source: str = "quiz") -> str:
        """Add a card to the spaced repetition review system."""
        card_id = str(uuid.uuid4())[:8]
        card = {
            "id": card_id,
            "topic": topic,
            "question": question,
            "answer": answer,
            "explanation": explanation,
            "source": source,
            "interval": 1,
            "next_review": datetime.now().isoformat(),
            "ease_factor": 2.5,
            "review_count": 0,
            "last_result": None,
            "created_at": datetime.now().isoformat()
        }
        self.data.setdefault("review_cards", []).append(card)
        self.data["last_updated"] = datetime.now().isoformat()
        self._save_data()
        return card_id

    def get_due_cards(self, limit: int = 20, topic: str = None) -> List[Dict]:
        """Get cards that are due for review, optionally filtered by topic."""
        now = datetime.now().isoformat()
        cards = self.data.get("review_cards", [])
        if topic:
            cards = [c for c in cards if c.get("topic") == topic]
        due = [c for c in cards if c["next_review"] <= now]
        due.sort(key=lambda x: x["next_review"])
        return due[:limit]

    def update_card_review(self, card_id: str, quality: int):
        """
        Update a card after review using SM-2 algorithm.
        quality: 0=forgot, 1=hard, 2=good, 3=easy
        """
        cards = self.data.get("review_cards", [])
        for card in cards:
            if card["id"] == card_id:
                card["review_count"] += 1
                if quality < 2:
                    # Forgot or hard: reset interval
                    card["interval"] = 1
                    card["last_result"] = "incorrect"
                else:
                    # Good or easy: increase interval
                    if card["review_count"] == 1:
                        card["interval"] = 1
                    elif card["review_count"] == 2:
                        card["interval"] = 3
                    else:
                        card["interval"] = int(card["interval"] * card["ease_factor"])
                    card["last_result"] = "correct"

                # Adjust ease factor
                card["ease_factor"] = max(1.3, card["ease_factor"] +
                                          (0.1 - (3 - quality) * (0.08 + (3 - quality) * 0.02)))

                # Set next review date
                next_dt = datetime.now() + timedelta(days=card["interval"])
                card["next_review"] = next_dt.isoformat()
                break

        self.data["last_updated"] = datetime.now().isoformat()
        self._save_data()

    def get_review_stats(self, topic: str = None) -> Dict:
        """Get review statistics, optionally filtered by topic."""
        cards = self.data.get("review_cards", [])
        if topic:
            cards = [c for c in cards if c.get("topic") == topic]
        now = datetime.now().isoformat()
        due_count = sum(1 for c in cards if c["next_review"] <= now)
        total_reviews = sum(c["review_count"] for c in cards)
        mastered = sum(1 for c in cards if c["interval"] >= 15)
        return {
            "total_cards": len(cards),
            "due_count": due_count,
            "total_reviews": total_reviews,
            "mastered": mastered
        }

    # ── Flashcards (智能闪卡) ──

    def add_flashcard(self, topic: str, front: str, back: str,
                      category: str = "general") -> str:
        """Add a flashcard."""
        card_id = str(uuid.uuid4())[:8]
        card = {
            "id": card_id,
            "topic": topic,
            "front": front,
            "back": back,
            "category": category,
            "mastered": False,
            "review_count": 0,
            "created_at": datetime.now().isoformat()
        }
        self.data.setdefault("flashcards", []).append(card)
        self.data["last_updated"] = datetime.now().isoformat()
        self._save_data()
        return card_id

    def get_flashcards(self, topic: str = None, mastered: bool = None) -> List[Dict]:
        """Get flashcards, optionally filtered."""
        cards = self.data.get("flashcards", [])
        if topic:
            cards = [c for c in cards if c["topic"] == topic]
        if mastered is not None:
            cards = [c for c in cards if c["mastered"] == mastered]
        return cards

    def update_flashcard_status(self, card_id: str, mastered: bool):
        """Mark a flashcard as mastered/unmastered."""
        for card in self.data.get("flashcards", []):
            if card["id"] == card_id:
                card["mastered"] = mastered
                card["review_count"] += 1
                break
        self.data["last_updated"] = datetime.now().isoformat()
        self._save_data()

    # ── Pomodoro (番茄钟) ──

    def record_pomodoro(self, topic: str, duration: int, completed: bool = True):
        """Record a pomodoro session."""
        session = {
            "timestamp": datetime.now().isoformat(),
            "topic": topic,
            "duration": duration,
            "completed": completed
        }
        self.data.setdefault("pomodoro_sessions", []).append(session)
        self.data["last_updated"] = datetime.now().isoformat()
        self._save_data()

    def get_pomodoro_stats(self, topic: str = None) -> Dict:
        """Get pomodoro statistics, optionally filtered by topic."""
        sessions = self.data.get("pomodoro_sessions", [])
        if topic:
            sessions = [s for s in sessions if s.get("topic") == topic]
        today = datetime.now().strftime("%Y-%m-%d")
        today_sessions = [s for s in sessions if s["timestamp"].startswith(today)]
        total_time = sum(s["duration"] for s in sessions)
        today_time = sum(s["duration"] for s in today_sessions)
        return {
            "total_sessions": len(sessions),
            "today_sessions": len(today_sessions),
            "total_time_minutes": total_time // 60,
            "today_time_minutes": today_time // 60,
            "streak_days": self._calculate_streak(topic)
        }

    def _calculate_streak(self, topic: str = None) -> int:
        """Calculate consecutive study days."""
        sessions = self.data.get("pomodoro_sessions", [])
        if topic:
            sessions = [s for s in sessions if s.get("topic") == topic]
        if not sessions:
            return 0
        dates = set()
        for s in sessions:
            dates.add(s["timestamp"][:10])
        streak = 0
        check = datetime.now()
        while True:
            d = check.strftime("%Y-%m-%d")
            if d in dates:
                streak += 1
                check -= timedelta(days=1)
            else:
                break
        return streak

    def get_adaptive_difficulty(self) -> str:
        """Recommend quiz difficulty based on recent performance."""
        quizzes = self.data.get("quiz_history", [])
        if len(quizzes) < 2:
            return "intermediate"
        recent = quizzes[-3:]
        avg_score = sum(q["score"] for q in recent) / len(recent)
        if avg_score >= 80:
            return "advanced"
        elif avg_score >= 60:
            return "intermediate"
        else:
            return "beginner"

    def clear_data(self):
        """Clear all learning data."""
        self.data = self._init_data_structure()
        self._save_data()
