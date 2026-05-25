import yaml
import json
import re
import streamlit as st
from study_agents import StudyAgents
from rag_helper import RAGHelper
from evaluation import LearningEvaluator
from typing import Optional, Dict, Any, List

class StudyAssistantHandler:
    def __init__(self, topic, subject_category, knowledge_level, learning_goal, 
                 time_available, learning_style, model_name="gpt-4o", provider="openai"):
        """
        Initialize the study assistant handler.
        
        Args:
            topic (str): The specific topic or subject to study
            subject_category (str): The category of the subject
            knowledge_level (str): Student's current knowledge level
            learning_goal (str): What the student wants to achieve
            time_available (str): How much time the student has
            learning_style (str): Student's preferred learning style
            model_name (str): The model to use
            provider (str): The AI provider ("openai" or "groq")
        """
        self.topic = topic
        self.subject_category = subject_category
        self.knowledge_level = knowledge_level
        self.learning_goal = learning_goal
        self.time_available = time_available
        self.learning_style = learning_style
        self.model_name = model_name
        self.provider = provider
        self.agents = StudyAgents(
            topic, subject_category, knowledge_level, learning_goal,
            time_available, learning_style, model_name, provider
        )
        self.config = self._load_config()
        self.rag_helper = None
        self.evaluator = LearningEvaluator()
    
    def _load_config(self):
        """
        Load the complete configuration from the YAML file.
        
        Returns:
            dict: A dictionary of configuration data
        """
        with open("prompts.yaml", "r", encoding="utf-8") as file:
            return yaml.safe_load(file)
    
    def _format_prompt(self, prompt_template, **kwargs):
        """
        Format a prompt template with variables.
        
        Args:
            prompt_template (str): The prompt template to format
            **kwargs: The variables to insert into the template
            
        Returns:
            str: The formatted prompt
        """
        return prompt_template.format(**kwargs)
    
    def get_profiling_initial_message(self) -> str:
        """
        Get the initial message for the profiling conversation.

        Returns:
            str: The initial greeting message from the profiler
        """
        return self.config["prompts"]["profiling"]["initial_message"]

    def profile_conversation(self, student_message: str, conversation_history: List[Dict],
                           current_profile: Dict) -> Dict:
        """
        Process a conversation turn for student profiling.

        Args:
            student_message (str): The student's latest message
            conversation_history (List[Dict]): Previous conversation messages
            current_profile (Dict): Currently extracted profile information

        Returns:
            Dict: Contains 'response', 'extracted_info', 'profile_complete', 'profile_summary'
        """
        profiler = self.agents.profiler_agent()

        # Format conversation history for the prompt
        history_text = ""
        for msg in conversation_history[-10:]:  # Last 10 messages for context
            role = "Student" if msg["role"] == "user" else "AI"
            history_text += f"{role}: {msg['content']}\n"

        # Format current profile
        profile_text = json.dumps(current_profile, ensure_ascii=False, indent=2)

        # Build the prompt
        prompt = self.config["prompts"]["profiling"]["followup_prompt"].format(
            current_profile=profile_text,
            conversation_history=history_text,
            student_message=student_message
        )

        # Get response from profiler agent
        response = profiler.run(prompt, stream=False)
        response_text = response.content

        # Parse JSON response
        try:
            # Try to extract JSON from the response
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                result = json.loads(json_str)
            else:
                result = {
                    "extracted_info": {},
                    "profile_complete": False,
                    "next_action": "ask_question",
                    "response_to_student": response_text,
                    "profile_summary": ""
                }
        except json.JSONDecodeError:
            result = {
                "extracted_info": {},
                "profile_complete": False,
                "next_action": "ask_question",
                "response_to_student": response_text,
                "profile_summary": ""
            }

        return result

    def get_profile_confirmation_message(self, profile_summary: str) -> str:
        """
        Format the profile confirmation message.

        Args:
            profile_summary (str): Summary of the collected profile

        Returns:
            str: Formatted confirmation message
        """
        return self.config["prompts"]["profiling"]["profile_confirmation"].format(
            profile_summary=profile_summary
        )

    def analyze_student(self):
        """
        Analyze the student's learning needs and create a profile.

        Returns:
            dict: Analysis results
        """
        results = {}

        with st.status("正在分析你的学习需求...", expanded=True) as status:
            status.update(label="正在创建学生画像...", state="running")

            analyzer = self.agents.student_analyzer_agent()
            analysis_prompt = self._format_prompt(
                self.config["prompts"]["student_analysis"]["base"],
                topic=self.topic,
                subject_category=self.subject_category,
                knowledge_level=self.knowledge_level,
                learning_goal=self.learning_goal,
                time_available=self.time_available,
                learning_style=self.learning_style
            )

            analysis_resp = analyzer.run(analysis_prompt, stream=False)
            analysis_result = analysis_resp.content
            results["analysis"] = analysis_result
            st.session_state.student_analysis = analysis_result

            status.update(label="分析完成！", state="complete")

        return results

    def analyze_student_stream(self):
        """
        Analyze the student's needs with streaming output.

        Yields:
            str: Chunks of the analysis result
        """
        analyzer = self.agents.student_analyzer_agent()
        analysis_prompt = self._format_prompt(
            self.config["prompts"]["student_analysis"]["base"],
            topic=self.topic,
            subject_category=self.subject_category,
            knowledge_level=self.knowledge_level,
            learning_goal=self.learning_goal,
            time_available=self.time_available,
            learning_style=self.learning_style
        )

        full_response = ""
        for chunk in analyzer.run(analysis_prompt, stream=True):
            if hasattr(chunk, 'content'):
                full_response += chunk.content
                yield chunk.content
        st.session_state.student_analysis = full_response

    def create_roadmap(self, student_analysis: str):
        """
        Create a personalized learning roadmap based on student analysis.

        Args:
            student_analysis (str): The student analysis from analyze_student()

        Returns:
            dict: Roadmap results
        """
        results = {}

        with st.status("正在创建你的个性化学习路线...", expanded=True) as status:
            status.update(label="正在设计学习路径...", state="running")

            roadmap_creator = self.agents.roadmap_creator_agent()
            roadmap_prompt = self._format_prompt(
                self.config["prompts"]["roadmap_creation"]["base"],
                student_analysis=student_analysis,
                topic=self.topic,
                learning_goal=self.learning_goal,
                time_available=self.time_available,
                knowledge_level=self.knowledge_level,
                learning_style=self.learning_style
            )

            roadmap_resp = roadmap_creator.run(roadmap_prompt, stream=False)
            roadmap_result = roadmap_resp.content

            # Try to parse JSON and store both raw and structured data
            try:
                json_start = roadmap_result.find('{')
                json_end = roadmap_result.rfind('}') + 1
                if json_start != -1 and json_end > json_start:
                    json_str = roadmap_result[json_start:json_end]
                    roadmap_data = json.loads(json_str)
                    results["roadmap"] = roadmap_data
                    results["roadmap_text"] = roadmap_result
                    st.session_state.learning_roadmap = roadmap_data
                    st.session_state.learning_roadmap_text = roadmap_result
                else:
                    results["roadmap"] = None
                    results["roadmap_text"] = roadmap_result
                    st.session_state.learning_roadmap = None
                    st.session_state.learning_roadmap_text = roadmap_result
            except json.JSONDecodeError:
                results["roadmap"] = None
                results["roadmap_text"] = roadmap_result
                st.session_state.learning_roadmap = None
                st.session_state.learning_roadmap_text = roadmap_result

            status.update(label="路线创建完成！", state="complete")

        return results
    
    def find_resources(self):
        """
        Find and recommend learning resources for the topic.

        Returns:
            dict: Resource recommendations
        """
        results = {}

        with st.status("正在查找学习资源...", expanded=True) as status:
            status.update(label="正在搜索资源...", state="running")
            
            resource_finder = self.agents.resource_finder_agent()
            resource_prompt = self._format_prompt(
                self.config["prompts"]["resource_finding"]["base"],
                topic=self.topic,
                learning_goal=self.learning_goal,
                knowledge_level=self.knowledge_level,
                learning_style=self.learning_style
            )
            
            resource_resp = resource_finder.run(resource_prompt, stream=False)
            resource_result = resource_resp.content
            results["resources"] = resource_result
            st.session_state.learning_resources = resource_result
            
            status.update(label="资源查找完成！", state="complete")

        return results

    def generate_mindmap(self, focus_area: str = ""):
        """
        Generate a mind map for the topic.

        Args:
            focus_area (str): Specific area to focus on

        Returns:
            dict: Contains 'mindmap' with Mermaid syntax
        """
        results = {}

        with st.status("Generating mind map...", expanded=True) as status:
            status.update(label="Creating mind map structure...", state="running")

            mindmap_agent = self.agents.mindmap_agent()
            mindmap_prompt = self._format_prompt(
                self.config["prompts"]["mindmap_generation"]["base"],
                topic=self.topic,
                knowledge_level=self.knowledge_level,
                focus_area=focus_area if focus_area else "general overview"
            )

            mindmap_resp = mindmap_agent.run(mindmap_prompt, stream=False)
            mindmap_result = mindmap_resp.content
            results["mindmap"] = mindmap_result

            status.update(label="Mind map generated!", state="complete")

        return results

    def generate_code_case(self, language: str = "Python", difficulty: str = "intermediate",
                          focus_area: str = ""):
        """
        Generate a coding exercise.

        Args:
            language (str): Programming language
            difficulty (str): Difficulty level
            focus_area (str): Specific area to focus on

        Returns:
            dict: Contains 'code_case' with the exercise
        """
        results = {}

        with st.status("Generating coding exercise...", expanded=True) as status:
            status.update(label="Creating code example...", state="running")

            code_agent = self.agents.code_case_agent()
            code_prompt = self._format_prompt(
                self.config["prompts"]["code_case_generation"]["base"],
                topic=self.topic,
                language=language,
                difficulty=difficulty,
                knowledge_level=self.knowledge_level,
                focus_area=focus_area if focus_area else "general application"
            )

            code_resp = code_agent.run(code_prompt, stream=False)
            code_result = code_resp.content
            results["code_case"] = code_result

            status.update(label="Code exercise generated!", state="complete")

        return results

    def generate_ppt_content(self, num_slides: int = 10):
        """
        Generate PPT content and create a real .pptx file.

        Args:
            num_slides (int): Number of slides to generate

        Returns:
            dict: Contains 'ppt_content' (raw text) and 'ppt_bytes' (.pptx file bytes)
        """
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.enum.text import PP_ALIGN
        import json
        import re

        results = {}

        with st.status("正在生成演示文稿...", expanded=True) as status:
            status.update(label="正在创建幻灯片结构...", state="running")

            ppt_agent = self.agents.ppt_agent()
            ppt_prompt = self._format_prompt(
                self.config["prompts"]["ppt_generation"]["base"],
                topic=self.topic,
                knowledge_level=self.knowledge_level,
                learning_goal=self.learning_goal,
                num_slides=num_slides
            )

            ppt_resp = ppt_agent.run(ppt_prompt, stream=False)
            ppt_result = ppt_resp.content
            results["ppt_content"] = ppt_result

            # Parse JSON from LLM response
            status.update(label="正在生成PPT文件...", state="running")
            try:
                # Try to extract JSON from the response
                json_match = re.search(r'\{[\s\S]*\}', ppt_result)
                if json_match:
                    ppt_data = json.loads(json_match.group())
                else:
                    ppt_data = json.loads(ppt_result)

                prs = Presentation()
                prs.slide_width = Inches(13.333)
                prs.slide_height = Inches(7.5)

                # Title slide
                slide_layout = prs.slide_layouts[0]  # Title slide layout
                slide = prs.slides.add_slide(slide_layout)
                title = slide.shapes.title
                subtitle = slide.placeholders[1]
                title.text = ppt_data.get("title", self.topic)
                subtitle.text = f"学习主题：{self.topic}"

                # Content slides
                slide_layout = prs.slide_layouts[1]  # Title and Content layout
                for slide_data in ppt_data.get("slides", []):
                    slide = prs.slides.add_slide(slide_layout)
                    title = slide.shapes.title
                    title.text = slide_data.get("title", "")

                    body = slide.placeholders[1]
                    tf = body.text_frame
                    tf.clear()

                    for i, point in enumerate(slide_data.get("content", [])):
                        if i == 0:
                            p = tf.paragraphs[0]
                        else:
                            p = tf.add_paragraph()
                        p.text = point
                        p.font.size = Pt(18)
                        p.space_after = Pt(8)

                    # Add speaker notes if available
                    notes = slide_data.get("speaker_notes", "")
                    if notes:
                        notes_slide = slide.notes_slide
                        notes_slide.notes_text_frame.text = notes

                # Save to bytes
                from io import BytesIO
                buffer = BytesIO()
                prs.save(buffer)
                buffer.seek(0)
                results["ppt_bytes"] = buffer.getvalue()

            except Exception as e:
                # If JSON parsing or PPT generation fails, still return raw content
                results["ppt_bytes"] = None
                results["error"] = str(e)

            status.update(label="演示文稿生成完成！", state="complete")

        return results

    def generate_quiz(self, difficulty_level: str = "intermediate",
                     focus_areas: str = "general", num_questions: int = 10):
        """
        Generate a quiz with structured questions and answers.

        Args:
            difficulty_level (str): The difficulty level of the quiz
            focus_areas (str): Specific areas to focus on
            num_questions (int): Number of questions to generate

        Returns:
            dict: Quiz content with 'quiz' (raw text) and 'quiz_data' (parsed JSON)
        """
        import json
        results = {}

        with st.status("正在生成测验...", expanded=True) as status:
            status.update(label="正在创建题目...", state="running")

            quiz_generator = self.agents.quiz_generator_agent()
            quiz_prompt = self._format_prompt(
                self.config["prompts"]["quiz_generation"]["base"],
                topic=self.topic,
                difficulty_level=difficulty_level,
                focus_areas=focus_areas,
                num_questions=num_questions
            )

            quiz_resp = quiz_generator.run(quiz_prompt, stream=False)
            quiz_result = quiz_resp.content
            results["quiz"] = quiz_result

            # Try to parse JSON from the response
            try:
                json_match = re.search(r'\{[\s\S]*\}', quiz_result)
                if json_match:
                    quiz_data = json.loads(json_match.group())
                else:
                    quiz_data = json.loads(quiz_result)
                results["quiz_data"] = quiz_data
            except Exception:
                results["quiz_data"] = None

            status.update(label="测验准备完成！", state="complete")

        return results
    
    def get_tutoring(self, student_question: str, context: str = "",
                    conversation_history: List[Dict] = None):
        """
        Get tutoring help on a specific question with multi-turn support.

        Args:
            student_question (str): The student's question
            context (str): Additional context
            conversation_history (List[Dict]): Previous conversation messages

        Returns:
            str: Tutoring response
        """
        tutor = self.agents.tutor_agent()

        # Build context from conversation history
        history_context = ""
        if conversation_history:
            history_context = "\n\nPREVIOUS CONVERSATION:\n"
            for msg in conversation_history[-6:]:  # Last 6 messages for context
                role = "Student" if msg["role"] == "user" else "Tutor"
                history_context += f"{role}: {msg['content'][:200]}...\n"

        full_context = f"{context}{history_context}" if context else history_context

        tutor_prompt = self._format_prompt(
            self.config["prompts"]["tutoring"]["base"],
            student_question=student_question,
            context=full_context,
            knowledge_level=self.knowledge_level,
            learning_style=self.learning_style
        )

        tutor_resp = tutor.run(tutor_prompt, stream=False)
        return tutor_resp.content

    def get_tutoring_stream(self, student_question: str, context: str = "",
                           conversation_history: List[Dict] = None):
        """
        Get tutoring help with streaming output.

        Args:
            student_question (str): The student's question
            context (str): Additional context
            conversation_history (List[Dict]): Previous conversation messages

        Yields:
            str: Chunks of the tutoring response
        """
        tutor = self.agents.tutor_agent()

        # Build context from conversation history
        history_context = ""
        if conversation_history:
            history_context = "\n\nPREVIOUS CONVERSATION:\n"
            for msg in conversation_history[-6:]:
                role = "Student" if msg["role"] == "user" else "Tutor"
                history_context += f"{role}: {msg['content'][:200]}...\n"

        full_context = f"{context}{history_context}" if context else history_context

        tutor_prompt = self._format_prompt(
            self.config["prompts"]["tutoring"]["base"],
            student_question=student_question,
            context=full_context,
            knowledge_level=self.knowledge_level,
            learning_style=self.learning_style
        )

        for chunk in tutor.run(tutor_prompt, stream=True):
            if hasattr(chunk, 'content'):
                yield chunk.content

    def initialize_rag(self, collection_name: str = "study_materials"):
        """
        Initialize RAG helper for document-based learning.
        
        Args:
            collection_name (str): Name for the document collection
        """
        self.rag_helper = RAGHelper(collection_name=collection_name)
    
    def add_document_to_rag(self, file_path: str, file_type: str = "pdf") -> bool:
        """
        Add a document to the RAG knowledge base.
        
        Args:
            file_path (str): Path to the document
            file_type (str): Type of document ("pdf" or "text")
            
        Returns:
            bool: Success status
        """
        if not self.rag_helper:
            self.initialize_rag()
        
        if file_type == "pdf":
            return self.rag_helper.load_pdf(file_path)
        elif file_type == "text":
            return self.rag_helper.load_text(file_path)
        return False
    
    def query_documents(self, question: str, k: int = 4):
        """
        Query the uploaded documents using RAG.
        
        Args:
            question (str): The question to ask
            k (int): Number of relevant chunks to retrieve
            
        Returns:
            str: Answer based on documents
        """
        if not self.rag_helper:
            return "No documents have been uploaded yet. Please upload study materials first."
        
        # Retrieve relevant context
        relevant_docs = self.rag_helper.query(question, k=k)
        
        if not relevant_docs:
            return "I couldn't find relevant information in your uploaded documents. Please try rephrasing your question or upload more materials."
        
        # Combine context
        context = "\n\n".join(relevant_docs)
        
        # Use RAG tutor agent
        rag_tutor = self.agents.rag_tutor_agent()
        rag_prompt = self._format_prompt(
            self.config["prompts"]["rag_query"]["base"],
            question=question,
            context=context
        )
        
        rag_resp = rag_tutor.run(rag_prompt, stream=False)
        return rag_resp.content
    
    def get_document_count(self) -> int:
        """
        Get the number of documents in the RAG knowledge base.
        
        Returns:
            int: Number of documents
        """
        if not self.rag_helper:
            return 0
        return self.rag_helper.get_document_count()
    
    def clear_documents(self) -> bool:
        """
        Clear all documents from the RAG knowledge base.
        
        Returns:
            bool: Success status
        """
        if not self.rag_helper:
            return False
        return self.rag_helper.clear_database()

    # Evaluation Methods

    def record_quiz_result(self, score: float, total_questions: int,
                          correct_answers: int, time_taken: int,
                          wrong_topics: List[str] = None, difficulty: str = "intermediate"):
        """
        Record a quiz result for evaluation.

        Args:
            score (float): Score percentage
            total_questions (int): Total questions
            correct_answers (int): Correct answers
            time_taken (int): Time in seconds
            wrong_topics (List[str]): Topics of wrong answers
            difficulty (str): Quiz difficulty
        """
        self.evaluator.record_quiz_result(
            topic=self.topic,
            difficulty=difficulty,
            score=score,
            total_questions=total_questions,
            correct_answers=correct_answers,
            time_taken=time_taken,
            wrong_topics=wrong_topics
        )

    def get_evaluation_report(self) -> str:
        """
        Generate an evaluation report using the evaluation agent.

        Returns:
            str: Evaluation report in markdown format
        """
        evaluation_data = self.evaluator.get_evaluation_summary(topic=self.topic)

        evaluator_agent = self.agents.evaluation_agent()
        eval_prompt = self._format_prompt(
            self.config["prompts"]["evaluation"]["base"],
            topic=self.topic,
            knowledge_level=self.knowledge_level,
            learning_goal=self.learning_goal,
            evaluation_data=json.dumps(evaluation_data, ensure_ascii=False, indent=2)
        )

        eval_resp = evaluator_agent.run(eval_prompt, stream=False)
        return eval_resp.content

    def get_learning_statistics(self) -> Dict:
        """
        Get learning statistics from the evaluator.

        Returns:
            Dict: Learning statistics
        """
        return self.evaluator.get_evaluation_summary(topic=self.topic)

    def clear_evaluation_data(self):
        """Clear all evaluation data."""
        self.evaluator.clear_data()

    # ── Flashcard Methods ──

    def generate_flashcards(self, num_cards: int = 10, focus_area: str = ""):
        """Generate flashcards using AI."""
        results = {}
        with st.status("正在生成闪卡...", expanded=True) as status:
            status.update(label="正在创建闪卡...", state="running")
            flashcard_agent = self.agents.flashcard_agent()
            flashcard_prompt = self._format_prompt(
                self.config["prompts"]["flashcard_generation"]["base"],
                topic=self.topic,
                knowledge_level=self.knowledge_level,
                focus_area=focus_area or "核心概念",
                num_cards=num_cards
            )
            resp = flashcard_agent.run(flashcard_prompt, stream=False)
            raw_result = resp.content
            results["raw"] = raw_result

            # Parse JSON
            try:
                json_match = re.search(r'\{[\s\S]*\}', raw_result)
                if json_match:
                    data = json.loads(json_match.group())
                else:
                    data = json.loads(raw_result)
                results["flashcards"] = data.get("flashcards", [])
            except Exception:
                results["flashcards"] = []

            status.update(label="闪卡生成完成！", state="complete")
        return results

    # ── Spaced Repetition Methods ──

    def add_wrong_answer_to_review(self, question: str, answer: str,
                                    explanation: str = ""):
        """Add a wrong quiz answer to the review system."""
        return self.evaluator.add_review_card(
            topic=self.topic,
            question=question,
            answer=answer,
            explanation=explanation,
            source="quiz"
        )

    def get_due_review_cards(self, limit: int = 20):
        """Get cards due for review."""
        return self.evaluator.get_due_cards(limit, topic=self.topic)

    def submit_review_result(self, card_id: str, quality: int):
        """Submit a review result (0=forgot, 1=hard, 2=good, 3=easy)."""
        self.evaluator.update_card_review(card_id, quality)

    def get_review_stats(self):
        """Get review statistics."""
        return self.evaluator.get_review_stats(topic=self.topic)

    # ── Pomodoro Methods ──

    def record_pomodoro(self, duration: int, completed: bool = True):
        """Record a pomodoro session."""
        self.evaluator.record_pomodoro(self.topic, duration, completed)

    def get_pomodoro_stats(self):
        """Get pomodoro statistics."""
        return self.evaluator.get_pomodoro_stats(topic=self.topic)

    # ── Adaptive Quiz ──

    def get_adaptive_difficulty(self):
        """Get recommended difficulty based on history."""
        return self.evaluator.get_adaptive_difficulty()
