from phi.agent import Agent
from phi.model.openai import OpenAIChat
from phi.model.groq import Groq
from phi.tools.duckduckgo import DuckDuckGo
import yaml
import os

class StudyAgents:
    def __init__(self, topic, subject_category, knowledge_level, learning_goal, 
                 time_available, learning_style, model_name="gpt-4o", provider="openai"):
        """
        Initialize study assistant agents with student information and model configuration.
        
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
        self.personas = self._load_personas()
    
    def _load_personas(self):
        """
        Load personas from the YAML file.
        
        Returns:
            dict: A dictionary of personas with system prompts
        """
        with open("prompts.yaml", "r", encoding="utf-8") as file:
            config = yaml.safe_load(file)
            return config.get("personas", {})
    
    def _get_learning_style_info(self):
        """
        Load learning style-specific information from the YAML file.
        
        Returns:
            dict: Learning style configuration
        """
        with open("prompts.yaml", "r", encoding="utf-8") as file:
            config = yaml.safe_load(file)
            return config.get("learning_styles", {}).get(self.learning_style, {})
    
    def _get_model(self, temperature=0.7):
        """
        Get the appropriate model based on the provider.
        
        Args:
            temperature (float): The temperature setting for the model
            
        Returns:
            Model: The configured model instance
        """
        if self.provider == "groq":
            return Groq(id=self.model_name, temperature=temperature)
        else:
            return OpenAIChat(id=self.model_name, temperature=temperature)
    
    def student_analyzer_agent(self):
        """
        Create a student analyzer agent that assesses learning needs and gaps.
        
        Returns:
            Agent: A student analysis-focused agent
        """
        system_prompt = self.personas.get("student_analyzer", {}).get("system_prompt", "")
        learning_style_info = self._get_learning_style_info()
        
        full_prompt = f"""{system_prompt}
        
        You are analyzing a student who wants to learn about {self.topic}.
        
        STUDENT PROFILE:
        - Current Knowledge Level: {self.knowledge_level}
        - Learning Goal: {self.learning_goal}
        - Available Time: {self.time_available}
        - Learning Style: {self.learning_style}
        - Learning Style Notes: {learning_style_info.get('description', '')}
        """
        
        return Agent(
            model=self._get_model(temperature=0.6),
            system_prompt=full_prompt
        )
    
    def roadmap_creator_agent(self):
        """
        Create a roadmap creator agent that designs personalized learning paths.
        
        Returns:
            Agent: A roadmap creation-focused agent
        """
        system_prompt = self.personas.get("roadmap_creator", {}).get("system_prompt", "")
        learning_style_info = self._get_learning_style_info()
        recommendations = learning_style_info.get('recommendations', [])
        
        full_prompt = f"""{system_prompt}
        
        You are creating a personalized learning roadmap for {self.topic}.
        
        STUDENT CONTEXT:
        - Knowledge Level: {self.knowledge_level}
        - Learning Goal: {self.learning_goal}
        - Time Available: {self.time_available}
        - Learning Style: {self.learning_style}
        
        LEARNING STYLE RECOMMENDATIONS:
        {chr(10).join(f'- {rec}' for rec in recommendations)}
        """
        
        return Agent(
            model=self._get_model(temperature=0.7),
            system_prompt=full_prompt
        )
    
    def quiz_generator_agent(self):
        """
        Create a quiz generator agent that creates assessments and practice questions.
        
        Returns:
            Agent: A quiz generation-focused agent
        """
        system_prompt = self.personas.get("quiz_generator", {}).get("system_prompt", "")
        
        full_prompt = f"""{system_prompt}
        
        You are creating quizzes for a student learning {self.topic}.
        
        STUDENT LEVEL: {self.knowledge_level}
        
        Ensure questions are appropriate for this knowledge level and help the student 
        progress toward their goal: {self.learning_goal}
        """
        
        return Agent(
            model=self._get_model(temperature=0.5),
            system_prompt=full_prompt
        )
    
    def tutor_agent(self):
        """
        Create a tutor agent that explains concepts and answers questions.
        
        Returns:
            Agent: A tutoring-focused agent
        """
        system_prompt = self.personas.get("tutor_agent", {}).get("system_prompt", "")
        learning_style_info = self._get_learning_style_info()
        
        full_prompt = f"""{system_prompt}
        
        You are tutoring a student on {self.topic}.
        
        STUDENT CONTEXT:
        - Knowledge Level: {self.knowledge_level}
        - Learning Style: {self.learning_style} - {learning_style_info.get('description', '')}
        
        Adapt your explanations to match their learning style and knowledge level.
        """
        
        return Agent(
            model=self._get_model(temperature=0.7),
            system_prompt=full_prompt
        )
    
    def resource_finder_agent(self):
        """
        Create a resource finder agent that searches for learning materials.
        
        Returns:
            Agent: A resource finding-focused agent with search capabilities
        """
        system_prompt = self.personas.get("resource_finder", {}).get("system_prompt", "")
        learning_style_info = self._get_learning_style_info()
        
        full_prompt = f"""{system_prompt}
        
        You are finding learning resources for {self.topic}.
        
        STUDENT PREFERENCES:
        - Knowledge Level: {self.knowledge_level}
        - Learning Style: {self.learning_style}
        - Learning Goal: {self.learning_goal}
        
        Prioritize resources that match the {self.learning_style} learning style.
        """
        
        return Agent(
            model=self._get_model(temperature=0.6),
            system_prompt=full_prompt
        )
    
    def profiler_agent(self):
        """
        Create a profiler agent that builds student profiles through conversation.

        Returns:
            Agent: A profiling-focused agent
        """
        system_prompt = self.personas.get("profiler", {}).get("system_prompt", "")

        full_prompt = f"""{system_prompt}

        You are building a learning profile for a student who wants to learn about {self.topic}.

        SUBJECT CONTEXT:
        - Subject Category: {self.subject_category}

        Your goal is to collect comprehensive profile information through friendly conversation.
        """

        return Agent(
            model=self._get_model(temperature=0.7),
            system_prompt=full_prompt
        )

    def mindmap_agent(self):
        """
        Create a mind map generator agent.

        Returns:
            Agent: A mind map generation-focused agent
        """
        system_prompt = self.personas.get("mindmap_generator", {}).get("system_prompt", "")

        full_prompt = f"""{system_prompt}

        You are creating a mind map for a student learning {self.topic}.

        STUDENT CONTEXT:
        - Knowledge Level: {self.knowledge_level}
        - Subject Category: {self.subject_category}

        Create mind maps that are appropriate for this student's level.
        """

        return Agent(
            model=self._get_model(temperature=0.5),
            system_prompt=full_prompt
        )

    def code_case_agent(self):
        """
        Create a code case generator agent for practical coding exercises.

        Returns:
            Agent: A code case generation-focused agent
        """
        system_prompt = self.personas.get("code_case_generator", {}).get("system_prompt", "")

        full_prompt = f"""{system_prompt}

        You are creating coding exercises for a student learning {self.topic}.

        STUDENT CONTEXT:
        - Knowledge Level: {self.knowledge_level}
        - Learning Goal: {self.learning_goal}
        - Subject Category: {self.subject_category}

        Create code examples that match the student's skill level and learning goals.
        """

        return Agent(
            model=self._get_model(temperature=0.5),
            system_prompt=full_prompt
        )

    def ppt_agent(self):
        """
        Create a PPT content generator agent.

        Returns:
            Agent: A PPT content generation-focused agent
        """
        system_prompt = self.personas.get("ppt_generator", {}).get("system_prompt", "")

        full_prompt = f"""{system_prompt}

        You are creating presentation content for a student learning {self.topic}.

        STUDENT CONTEXT:
        - Knowledge Level: {self.knowledge_level}
        - Learning Goal: {self.learning_goal}
        - Subject Category: {self.subject_category}

        Create presentation content that is clear, well-structured, and appropriate for this level.
        """

        return Agent(
            model=self._get_model(temperature=0.5),
            system_prompt=full_prompt
        )

    def flashcard_agent(self):
        """
        Create a flashcard generator agent.

        Returns:
            Agent: A flashcard generation-focused agent
        """
        system_prompt = self.personas.get("ppt_generator", {}).get("system_prompt", "")

        full_prompt = f"""你是一位教育内容专家，擅长将知识点提炼为简洁的闪卡。

        你正在为学习 {self.topic} 的学生生成闪卡。

        学生背景：
        - 知识水平：{self.knowledge_level}
        - 学习目标：{self.learning_goal}
        - 学科类别：{self.subject_category}

        生成的闪卡应简洁、准确、适合记忆复习。
        """

        return Agent(
            model=self._get_model(temperature=0.5),
            system_prompt=full_prompt
        )

    def evaluation_agent(self):
        """
        Create an evaluation agent that analyzes learning progress.

        Returns:
            Agent: An evaluation-focused agent
        """
        system_prompt = self.personas.get("evaluation_analyst", {}).get("system_prompt", "")

        full_prompt = f"""{system_prompt}

        You are evaluating the learning progress of a student studying {self.topic}.

        STUDENT CONTEXT:
        - Knowledge Level: {self.knowledge_level}
        - Learning Goal: {self.learning_goal}
        - Subject Category: {self.subject_category}

        Provide detailed, actionable insights based on the learning data provided.
        """

        return Agent(
            model=self._get_model(temperature=0.6),
            system_prompt=full_prompt
        )

    def rag_tutor_agent(self, knowledge_base=None):
        """
        Create a RAG-enabled tutor agent that can answer questions using uploaded documents.
        
        Args:
            knowledge_base: The knowledge base/vector store to use for RAG
            
        Returns:
            Agent: A RAG-enabled tutoring agent
        """
        system_prompt = self.personas.get("tutor_agent", {}).get("system_prompt", "")
        
        full_prompt = f"""{system_prompt}
        
        You are tutoring a student on {self.topic} using provided study materials.
        
        IMPORTANT:
        - Base your answers on the provided context from the student's documents
        - If information isn't in the provided context, acknowledge this
        - Cite specific sections when referencing the materials
        - Help the student understand the material deeply
        
        STUDENT LEVEL: {self.knowledge_level}
        """
        
        agent_config = {
            "model": self._get_model(temperature=0.6),
            "system_prompt": full_prompt
        }
        
        # Add knowledge base if provided
        if knowledge_base:
            agent_config["knowledge_base"] = knowledge_base
            agent_config["search_knowledge"] = True
        
        return Agent(**agent_config)
