import google.generativeai as genai
from typing import Dict, List, Optional, Any
import json
import os

class GeminiService:
    """Service for Gemini AI integration"""
    
    def __init__(self, api_key: Optional[str] = None):
        # Use new API key with better quota (Default Gemini API Key)
        self.api_key = api_key or 'AIzaSyCl1zPkJHkPT8MIZAuUafCn-30Gt-fISaE'
        if self.api_key:
            genai.configure(api_key=self.api_key)
            # Use free, fast model with better quota limits
            self.model = genai.GenerativeModel('gemini-2.0-flash')
        else:
            self.model = None
            print("Warning: Gemini API key not configured. Using fallback responses.")
    
    def generate_tutor_response(self, message: str, context: Dict[str, Any]) -> str:
        """Chat with the AI tutor"""
        if not self.model:
            return "I'm currently running in offline mode, so I can't answer live questions. But keep studying!"
            
        prompt = f"""
        Act as an encouraging, knowledgeable, and friendly AI Tutor for the Adaptive Learning Platform.
        
        Context:
        - Student Name: {context.get('username', 'Learner')}
        - Current Topic: {context.get('current_topic', 'General Learning')}
        - Learning Style: {context.get('learning_style', 'Mixed')}
        
        Student Question: "{message}"
        
        Instructions:
        1. Answer directly and concisely.
        2. Adapt your explanation to their learning style ({context.get('learning_style')}):
           - Visual: Use spatial words, describe diagrams, use emojis.
           - Auditory: Use conversational ("Listen...") tone, discuss sounds.
           - Kinesthetic: Suggest trying it out, use action verbs.
           - Reading/Writing: Provide clear definitions and lists.
        3. Be encouraging and supportive.
        4. Keep response under 100 words unless complex.
        
        Response:
        """
        
        try:
            if not self.model:
                 return self._local_tutor_response(message, context)
            
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Tutor Error: {e}")
            # Fallback to local rule-based tutor if API fails
            return self._local_tutor_response(message, context)

    def _local_tutor_response(self, message: str, context: Dict[str, Any]) -> str:
        """Local rule-based tutor for offline mode"""
        msg = message.lower()
        
        # Greeting
        if any(x in msg for x in ["hi", "hello", "hey", "greetings"]):
            return f"Hello {context.get('username', 'Learner')}! I'm your AI Learning Assistant. I'm here to help you find courses, understand complex topics, or just guide you through the platform. What's on your mind today?"

        # Course recommendations
        if "course" in msg or "recommend" in msg or "suggest" in msg:
            if "python" in msg:
                return "For Python, I highly recommend our **'Python Masterclass'**. It covers everything from variables to advanced data structures. Would you like me to take you to it?"
            if "web" in msg or "html" in msg or "css" in msg:
                 return "If you're interested in building websites, check out the **'Web Development Bootcamp'**. It's hands-on and perfect for building your portfolio."
            return "I can definitely help with that. Are you interested in **Programming**, **Data Science**, or **Web Development**? Let me know, and I'll find the perfect match for you."
            
        # Explanations / Concepts
        if "what is" in msg or "explain" in msg or "how to" in msg:
            if "python" in msg:
                return "Python is a high-level, interpreted programming language known for its readability. It's great for web development, data analysis, AI, and more. Try typing `print('Hello, World!')` to run your first program!"
            if "variable" in msg:
                return "Think of a **variable** like a labeled box where you can store data. In Python, you create one like this: `box_name = 'value'`. You can change what's in the box anytime!"
            if "loop" in msg:
                return "A **loop** lets you repeat an action multiple times. A `for` loop is like reading a book page by page, while a `while` loop is like waiting until it stops raining to go outside."
            return "That's a great question. While I'm in offline mode, I can't browse the entire web, but I can help you with core programming concepts. Try asking about specific topics like 'loops', 'variables', or 'functions'."
            
        # Navigation / Help
        if "where" in msg or "find" in msg:
             if "test" in msg or "quiz" in msg:
                 return "You can find quizzes in the **'Tests'** tab at the top of the page. They are a great way to verify your skills!"
             if "profile" in msg or "account" in msg:
                 return "Your profile settings are available under the user menu in the top right corner."

        # Encouragement / Status
        if "thank" in msg:
            return "You're very welcome! Happy learning! 🚀"
        
        if "who are you" in msg:
            return "I am the Adaptive Learning AI. My goal is to personalize your education and help you learn faster and more effectively."

        # Default Fallback with style
        return "I'm always listening! I'm currently operating in **local mode** (offline), so my knowledge is limited to this platform's core subjects. Try asking me to **'recommend a course'** or **'explain variables'**."

    def generate_course_recommendations(
        self,
        learning_style: str,
        completed_courses: List[str],
        user_goal: str,
        experience_level: str
    ) -> Dict:
        """Generate personalized course recommendations"""
        
        prompt = f"""Based on the following student profile, recommend 5 courses:
- Learning Style: {learning_style}
- Completed Courses: {', '.join(completed_courses) if completed_courses else 'None'}
- Goal: {user_goal}
- Experience Level: {experience_level}

Provide recommendations with reasoning. Format as JSON:
{{
  "recommendations": [
    {{
      "title": "Course Title",
      "reasoning": "Why this course is recommended",
      "learningStyleMatch": 85,
      "difficulty": "INTERMEDIATE",
      "estimatedDuration": 40
    }}
  ]
}}"""
        
        return self._call_gemini(prompt)
    
    def generate_learning_path(
        self,
        target_skill: str,
        current_level: str,
        learning_style: str,
        time_available_weeks: int
    ) -> Dict:
        """Generate personalized learning path"""
        
        prompt = f"""Create a personalized {time_available_weeks}-week learning path for someone who wants to learn {target_skill}.
Current level: {current_level}
Learning style: {learning_style}

Provide a week-by-week breakdown with specific topics, resources, and milestones.
Format as JSON:
{{
  "weeks": [
    {{
      "week": 1,
      "topics": ["Topic 1", "Topic 2"],
      "resources": ["Resource 1", "Resource 2"],
      "milestone": "Complete fundamentals",
      "learningStyleTips": "Tips for {learning_style} learners"
    }}
  ]
}}"""
        
        return self._call_gemini(prompt)
    
    def adapt_content_for_learning_style(
        self,
        content: str,
        learning_style: str
    ) -> str:
        """Adapt content for specific learning style"""
        
        style_instructions = {
            'VISUAL': 'Add visual descriptions, suggest diagrams, use spatial metaphors',
            'AUDITORY': 'Add discussion points, suggest audio resources, use conversational tone',
            'KINESTHETIC': 'Add hands-on exercises, practical examples, interactive elements',
            'READING_WRITING': 'Add detailed explanations, suggest reading materials, include note-taking tips'
        }
        
        instruction = style_instructions.get(learning_style, 'Make it engaging')
        
        prompt = f"""Adapt the following educational content for a {learning_style} learner.
{instruction}:

{content}

Provide the adapted content in a clear, engaging format."""
        
        response = self._call_gemini(prompt)
        return response.get('text', content) if isinstance(response, dict) else content
    
    def generate_personalized_explanation(
        self,
        concept: str,
        learning_style: str,
        attempt_count: int,
        previous_errors: str
    ) -> str:
        """Generate personalized explanation for struggling students"""
        
        prompt = f"""A student is struggling with the concept of '{concept}' (attempt #{attempt_count}).
Their learning style is {learning_style}.
Previous errors: {previous_errors}

Provide a clear, personalized explanation using their preferred learning style.
Include:
1. Simple analogy
2. Step-by-step breakdown
3. Common pitfalls to avoid
4. Practice suggestions

Format as clear, encouraging text."""
        
        response = self._call_gemini(prompt)
        return response.get('text', f"Let's break down {concept} step by step...") if isinstance(response, dict) else str(response)
    
    def predict_progress_and_suggest_interventions(
        self,
        course_name: str,
        current_progress: float,
        days_elapsed: int,
        target_days: int,
        engagement_pattern: str
    ) -> Dict:
        """Predict course completion and suggest interventions"""
        
        prompt = f"""Analyze this student's progress:
- Course: {course_name}
- Progress: {current_progress}% complete after {days_elapsed} days (target: {target_days} days)
- Engagement pattern: {engagement_pattern}

Predict likelihood of completion and suggest specific interventions if needed.
Format as JSON:
{{
  "completionProbability": 75,
  "riskLevel": "medium",
  "interventions": ["Suggestion 1", "Suggestion 2"],
  "reasoning": "Analysis of progress"
}}"""
        
        return self._call_gemini(prompt)
    
    def generate_adaptive_quiz(
        self,
        topic: str,
        difficulty: str,
        learning_style: str,
        question_count: int = 5
    ) -> Dict:
        """Generate adaptive quiz questions"""
        
        prompt = f"""Generate {question_count} {difficulty}-level quiz questions about '{topic}' optimized for {learning_style} learners.

Format as JSON:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correctAnswer": 0,
      "explanation": "Why this is correct",
      "learningStyleHint": "Hint for {learning_style} learners"
    }}
  ]
}}"""
        
        return self._call_gemini(prompt)
    
    def generate_course_content(self, topic: str, difficulty: str = "Intermediate", weeks: int = 8, goal: str = "") -> Dict[str, Any]:
        """Generate comprehensive course content using Gemini"""
        if not self.model:
            return self._get_fallback_course(topic, difficulty)
            
        prompt = f"""
        IMPORTANT: You must respond with ONLY valid JSON. No additional text, explanations, or markdown formatting.
        
        Create a comprehensive course structure for the topic '{topic}' at {difficulty} difficulty level.
        Target Duration: {weeks} weeks.
        User Goal: {goal}
        
        Return ONLY the JSON response with this exact structure:
        
        {{
            "title": "engaging and descriptive course title",
            "description": "2-3 sentence course description",
            "objectives": ["Objective 1", "Objective 2", "Objective 3"],
            "modules": [
                {{
                    "title": "Module 1: Fundamentals",
                    "topics": ["Topic 1", "Topic 2"],
                    "lessons": [
                        {{
                            "title": "Lesson Title",
                            "content": "Detailed lesson content explaining the concept...",
                            "video_search_term": "specific search query for finding the best youtube video for this lesson",
                            "duration_minutes": 15
                        }}
                    ]
                }}
            ],
            "prerequisites": ["prerequisite 1", "prerequisite 2"],
            "estimated_hours": {weeks * 5},
            "total_duration_hours": {weeks * 5},
            "difficulty": "{difficulty.upper()}",
            "tags": ["tag1", "tag2", "tag3"]
        }}
        
        Generate {max(3, weeks // 2)} modules with 2-3 lessons each. Content should be educational and practical, aligned with the user's goal.
        RESPOND WITH ONLY THE JSON OBJECT - NO OTHER TEXT.
        """
        
        try:
            response = self.model.generate_content(prompt)
            if response.text:
                return self._parse_json_response(response.text, topic, difficulty)
            return self._get_fallback_course(topic, difficulty)
        except Exception as e:
            print(f"Error generating course: {str(e)}")
            return self._get_fallback_course(topic, difficulty)

    def generate_test(self, topic: str, difficulty: str = "Intermediate", num_questions: int = 5) -> Dict[str, Any]:
        """Generate a quiz/test using Gemini with strict validation"""
        if not self.model:
            return self._get_fallback_test(topic, difficulty, num_questions)
            
        prompt = f"""
        IMPORTANT: You must respond with ONLY valid JSON. No additional text, explanations, or markdown formatting.
        
        Create a {num_questions}-question multiple choice test on '{topic}' at {difficulty} level.
        Return ONLY the JSON response with this exact structure:
        
        {{
            "title": "{topic} Skill Assessment",
            "description": "Test your knowledge of {topic}",
            "questions": [
                {{
                    "id": 1,
                    "question_text": "Question text here?",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correct_option": 0,
                    "explanation": "Explanation for why the correct option is the right answer."
                }}
            ],
            "passing_score": 70
        }}
        
        Ensure:
        1. "options" is a list of exactly 4 distinct strings.
        2. "correct_option" is the integer index (0-3) of the correct answer.
        3. Questions should be relevant to {topic} and aligned with {difficulty} difficulty.
        4. "explanation" provides educational value.
        """
        
        try:
            response = self.model.generate_content(prompt)
            if response.text:
                # Use generic parser first
                result = self._parse_json_response(response.text, topic, difficulty)
                
                # STRICT VALIDATION
                if not isinstance(result, dict) or 'questions' not in result:
                    print("Validation Failed: Invalid JSON structure")
                    raise ValueError("Invalid JSON structure")
                    
                questions = result.get('questions', [])
                if not questions or len(questions) < num_questions // 2: # Allow slightly fewer but not empty
                    print("Validation Failed: Too few questions")
                    raise ValueError("Too few questions")
                
                validated_questions = []
                for i, q in enumerate(questions):
                    # Validate Options
                    options = q.get('options', [])
                    if not isinstance(options, list) or len(options) < 2:
                        print(f"Validation Failed: Invalid options for Q{i}")
                        continue # Skip bad question
                        
                    # Check for duplicates or empty options
                    clean_options = [str(o).strip() for o in options if str(o).strip()]
                    if len(set(clean_options)) != len(clean_options) or len(clean_options) < 2:
                        print(f"Validation Failed: Duplicate or empty options for Q{i}")
                        continue
                        
                    # Ensure correct_option is valid info
                    correct = q.get('correct_option', 0)
                    if not isinstance(correct, int) or correct < 0 or correct >= len(clean_options):
                         q['correct_option'] = 0 # Fallback to first
                    
                    # Ensure Explanation
                    if not q.get('explanation'):
                        q['explanation'] = f"The correct answer is {clean_options[q['correct_option']]}."
                        
                    q['id'] = i + 1
                    q['options'] = clean_options
                    validated_questions.append(q)
                
                if len(validated_questions) < 1:
                    print("Validation Failed: No valid questions remained")
                    raise ValueError("No valid questions")
                
                result['questions'] = validated_questions
                return result

            return self._get_fallback_test(topic, difficulty, num_questions)
        except Exception as e:
            print(f"Error generating test: {str(e)}")
            return self._get_fallback_test(topic, difficulty, num_questions)

    def _parse_json_response(self, response_text: str, topic: str, difficulty: str, is_test: bool = False) -> Dict[str, Any]:
        """Robustly parse JSON response from AI"""
        try:
            # Clean response text
            clean_text = response_text.strip()
            
            # Remove markdown code blocks
            if "```json" in clean_text:
                clean_text = clean_text.split("```json")[1].split("```")[0]
            elif "```" in clean_text:
                clean_text = clean_text.split("```")[1].split("```")[0]
                
            # Extract JSON object
            start_idx = clean_text.find('{')
            end_idx = clean_text.rfind('}')
            
            if start_idx != -1 and end_idx != -1:
                clean_text = clean_text[start_idx:end_idx+1]
                
            return json.loads(clean_text)
        except Exception as e:
            print(f"JSON parsing error: {str(e)}")
            print(f"Raw text: {response_text}")
            if is_test:
                return self._get_fallback_test(topic, difficulty, 5)
            return self._get_fallback_course(topic, difficulty)

    def _get_fallback_course(self, topic: str, difficulty: str) -> Dict[str, Any]:
        """Generate CodeChef-level detailed curriculum (12 Modules / 36 Lessons)"""
        # Architectural Knowledge Matrix for Industrial Grade Education
        knowledge_matrix = [
            {"s": "Low-level Memory Design", "d": "RAM fragmentation & CPU registers", "c": "Pointer* p = (Pointer*)malloc(sizeof(Node)); // HEAP init", "q": "How does manual allocation prevent overhead?"},
            {"s": "Runtime Logic Loops", "d": "event-driven architecture & stack frames", "c": "while(runtime.active) { stack.push(ctx); }", "q": "What is the primary job of a runtime event loop?"},
            {"s": "Lexical Scoping Formalism", "d": "compiler optimization & closures", "c": "const SCOPE_ID = 0xAF; // Lexical Binding", "q": "Identify a benefit of static lexical scoping."},
            {"s": "Container Orchestration", "d": "virtualization & isolation layers", "c": "docker run --cap-add=SYS_ADMIN system;", "q": "Why isolate execution in containers?"},
            {"s": "Dependency Graph Theory", "d": "vertex resolution & tree shaking", "c": "npm list --depth=0; // Dependency Root", "q": "Define the 'Tree Shaking' optimization goal."},
            {"s": "CI/CD Pipeline Architecture", "d": "automation & caching logic", "c": "jobs: { build: { cache: 'v1' } }", "q": "What improves build speed in a CI/CD environment?"},
            {"s": "Algorithmic Complexity", "d": "big-O & space-time tradeoffs", "c": "while(low <= high) { mid = (low+high)/2; }", "q": "What is the complexity of a Binary Search?"},
            {"s": "SOLID Design Patterns", "d": "interface segregation & Liskov", "c": "class Service implements IRepository { ... }", "q": "What does 'S' signify in SOLID principles?"},
            {"s": "Functional Paradigm Mastery", "d": "immutability & monad logic", "c": "const result = pipe(data, map, filter);", "q": "Identify a core trait of Functional Programming."},
            {"s": "Concurrency Control", "d": "mutexes, locks & race conditions", "c": "mutex.lock(); try { state++; } finally { release(); }", "q": "How is a race condition technically mitigated?"},
            {"s": "Reactive Stream Processing", "d": "backpressure & observability", "c": "stream.pipe(throttle(100)).subscribe();", "q": "What is the purpose of reactive backpressure?"},
            {"s": "Domain-Driven Design (DDD)", "d": "aggregate roots & bounded context", "c": "Aggregate.save() { db.commit(); }", "q": "Define an 'Aggregate' in DDD architecture."},
            {"s": "API Gateway Patterns", "d": "throttling & request routing", "c": "gateway.route('/v1').throttle(100);", "q": "What is the role of an API Gateway?"},
            {"s": "Database Normalization (3NF)", "d": "redundancy reduction & keys", "c": "ALTER TABLE add CONSTRAINT fk_id...", "q": "Why normalize a database to 3NF?"},
            {"s": "Distributed Cache Strategy", "d": "Redis, LRU & TTL management", "c": "redis.set(key, val, 'EX', 3600);", "q": "Explain the LRU eviction policy."},
            {"s": "Microservice Communication", "d": "gRPC vs REST performance", "c": "service.call(proto_payload);", "q": "When is gRPC preferred over REST?"},
            {"s": "Security Hardening (JWT)", "d": "token signatures & payload claims", "c": "header.payload.signature", "q": "Where is the secret stored in a JWT flow?"},
            {"s": "XSS & CSRF Mitigation", "d": "sanitization & token validation", "c": "Content-Security-Policy: default-src 'self';", "q": "Goal of Content Security Policy?"},
            {"s": "SQL Injection Prevention", "d": "parameterized queries", "c": "db.execute('SELECT * FROM users WHERE id=?', [id]);", "q": "How do prepared statements stop SQLi?"},
            {"s": "Elastic Scaling Logic", "d": "horizontal vs vertical scaling", "c": "autoscaler.scale(cpu_usage > 0.8);", "q": "Identify a drawback of vertical scaling."},
            {"s": "System Observability", "d": "distributed tracing & logging", "c": "trace.startSpan('req-id-01');", "q": "What is the focus of distributed tracing?"},
            {"s": "Failover & Disaster Recovery", "d": "RPO, RTO & snapshots", "c": "region.primary.failover(region.secondary);", "q": "Define Recovery Point Objective (RPO)."},
            {"s": "Eventual Consistency", "d": "CAP theorem & replication", "c": "db.write(node_a); sync(node_b);", "q": "What does the 'C' in CAP theorem mean?"},
            {"s": "Websocket Real-time Data", "d": "duplex communication pipes", "c": "socket.emit('data', chunk);", "q": "Why use WebSockets over Polling?"},
            {"s": "Performance Profiling", "d": "Flame graphs & memory leaks", "c": "profile.start(); findLeaks();", "q": "Identify a tool for flame graph analysis."},
            {"s": "Compliance Engineering", "d": "GDPR, HIPAA & encryption", "c": "data.encrypt(aes_256);", "q": "Role of data anonymization in compliance?"},
            {"s": "Legacy System Migration", "d": "Strangler pattern implementation", "c": "router.bridge(new_v, old_v);", "q": "What is the 'Strangler Fig' pattern?"},
            {"s": "Cloud-Native Serverless", "d": "cold starts & statefulness", "c": "exports.handler = async (ev) => {};", "q": "What defines a serverless runtime?"},
            {"s": "Load Balancing Algorithms", "d": "Round Robin & Weighted distribution", "c": "lb.distribute(request, nodes);", "q": "How does Weighted Round Robin work?"},
            {"s": "Unit Testing Infrastructure", "d": "Mocks, Stubs & Assertions", "c": "expect(service.call()).toBe(true);", "q": "Why mock external APIs in tests?"},
            {"s": "Technical Documentation", "d": "Swagger, OpenAPI & JSDoc", "c": "/** @api {get} /id */", "q": "Primary benefit of OpenAPI specs?"},
            {"s": "Code Review Excellence", "d": "static analysis & readability", "c": "PR.review(standards);", "q": "What is the goal of code reviews?"},
            {"s": "Service Mesh Networking", "d": "Sidecar proxies & mTLS", "c": "envoy.intercept(traffic);", "q": "Why use a service mesh for security?"},
            {"s": "Kubernetes Pod Management", "d": "Replicas & health probes", "c": "kubectl get pods --all-namespaces;", "q": "Initial role of a K8s Deployment?"},
            {"s": "Advanced Git Orchestration", "d": "Rebase, Cherry-pick & Hooks", "c": "git rebase -i HEAD~3;", "q": "When is git rebase preferred over merge?"},
            {"s": "Final Engineering Assembly", "d": "System integration & deployment", "c": "system.ready(); deploy.prod();", "q": "Last step before production release?"}
        ]
        
        module_titles = [
            "Industrial Architecture Foundations", "Advanced Execution Ecosystems", "Technical Language Internals",
            "Elite Containerization & Ops", "Modular Dependency Management", "Industrial Build Pipelines",
            "Algorithm Design & Analysis", "Object-Oriented Excellence", "Functional Logic Mastery",
            "Concurrent Performance Control", "Reactive System Architectures", "Enterprise Strategic Engineering"
        ]
        
        modules = []
        for i, m_title in enumerate(module_titles):
            lessons = []
            for j in range(3):
                idx = (i * 3) + j
                k = knowledge_matrix[idx]
                lt = ["Foundational Theory", "Enterprise Implementation", "Industrial Optimization"][j]
                
                lessons.append({
                    "title": f"M{i+1}.{j+1}: {k['s']}",
                    "content": f"""
                        <div class="technical-article">
                            <div style="background: rgba(99, 102, 241, 0.05); padding: 30px; border-radius: 16px; border-left: 6px solid var(--primary); margin-bottom: 32px;">
                                <h2 style="margin-top: 0; color: var(--dark); font-size: 28px;">{lt}: {k['s']}</h2>
                                <p style="font-size: 18px; color: var(--text); line-height: 1.6;">Welcome to the <strong>Industry-Grade Track</strong> for {topic}. This curriculum is designed to mirror the technical rigor of platforms like CodeChef and MIT OpenCourseWare. We are analyzing <em>{k['s']}</em> specifically within the context of {topic}.</p>
                            </div>

                            <h3 style="color: var(--primary); font-size: 22px; border-bottom: 2px solid #e2e8f0; padding-bottom: 10px;">1. Engineering Specification</h3>
                            <p>In high-performance {topic} systems, {k['s']} is the critical layer responsible for resource orchestration. Experts focus on <strong>{k['d']}</strong> to ensure sub-millisecond execution times. Failure to optimize this layer often leads to cascading failures in production-grade {topic} deployments.</p>
                            
                            <ul style="margin: 20px 0; columns: 2;">
                                <li><strong>Throughput:</strong> Maximizing {k['s']} efficiency.</li>
                                <li><strong>Reliability:</strong> Handling edge cases in {k['d']}.</li>
                                <li><strong>Security:</strong> Hardening the communication pipe.</li>
                                <li><strong>Scalability:</strong> Managing 10k+ concurrent nodes.</li>
                            </ul>

                            <h3 style="color: var(--primary); font-size: 22px; margin-top: 40px;">2. Industrial Implementation Syntax</h3>
                            <p>The following technical implementation is the industry standard for <em>{k['s']}</em> in modern architecture. Notice how the logic scales with {k['d']}:</p>
                            
                            <div style="background: #0f172a; padding: 24px; border-radius: 12px; margin: 24px 0; box-shadow: var(--shadow-lg);">
                                <pre style="margin: 0; color: #38bdf8; font-family: 'Fira Code', monospace; line-height: 1.7; font-size: 15px;"><code>// {lt} - {topic} Core
{k['c']}

/**
 * Technical Reason: {k['d']}
 * Goal: Minimize latency in the {topic} engine by 25%.
 * Status: Production Ready [VERIFIED]
 */</code></pre>
                            </div>

                            <div style="background: #f8fafc; padding: 24px; border-radius: 12px; border: 1px dashed var(--border); margin-top: 40px;">
                                <h4 style="margin-top: 0;">🎓 Expert Engineering Tip</h4>
                                <p style="margin-bottom: 0;">Regularly auditing the <strong>{k['d']}</strong> logic during the deployment phase is essential for maintaining graduation-level technical compliance. In {topic}, this represents the difference between a mid-level implementation and an enterprise-grade system.</p>
                            </div>
                        </div>
                    """,
                    "video_search_term": f"{topic} {k['s']} architecture tutorial",
                    "duration_minutes": 45,
                    "quiz_questions": [
                        {
                            "question": k['q'],
                            "options": [f"Optimizing {k['d']}", "Ignoring the stack", "External UI styling", "Manual metadata entry"],
                            "correct_answer": 0,
                            "explanation": f"The core requirement for industrial-grade {topic} is the absolute mastery of {k['d']}."
                        },
                        {
                            "question": f"Which best describes the {lt} phase of {m_title}?",
                            "options": ["Mission Critical", "Optional Support", "Visual Polish", "Deprecated Logic"],
                            "correct_answer": 0,
                            "explanation": f"The {lt} phase is the foundational prerequisite for any functional {topic} deployment."
                        },
                        {
                            "question": f"In {topic}, what is the primary risk of misconfiguring {k['s']}?",
                            "options": ["System Degradation", "Better Performance", "Random Success", "Static Execution"],
                            "correct_answer": 0,
                            "explanation": f"Inaccurate {k['s']} logic results in immediate performance bottlenecks and architectural drift."
                        }
                    ]
                })
            modules.append({"title": m_title, "lessons": lessons})
            
        return {
            "title": topic,
            "description": f"Master of {topic}: Professional Track. An industrial-grade curriculum covering {topic} from memory registers to distributed enterprise patterns.",
            "modules": modules,
            "difficulty": difficulty.upper(),
            "tags": [topic, "Industrial", "Elite", "Certificate-Track"],
            "total_duration_hours": 120
        }


    def _get_fallback_test(self, topic: str, difficulty: str, num_questions: int) -> Dict[str, Any]:
        """Generate fallback test content with topic-specific questions"""
        import random
        
        # Pre-defined questions for common topics
        topic_questions = {
            "python": [
                {"q": "What is the correct file extension for Python files?", "opts": [".py", ".python", ".pt", ".p"], "correct": 0, "expl": "Python files always use the .py extension."},
                {"q": "How do you create a variable with the numeric value 5?", "opts": ["x = 5", "x = int(5)", "dim x as integer = 5", "int x = 5"], "correct": 0, "expl": "In Python, variables are created when you assign a value to them."},
                {"q": "Which method can be used to return a string in upper case letters?", "opts": ["upper()", "uppercase()", "top()", "uc()"], "correct": 0, "expl": "The upper() method returns a string where all characters are in upper case."},
                {"q": "Which operator is used to multiply numbers?", "opts": ["*", "x", "#", "%"], "correct": 0, "expl": "The * operator is used for multiplication in Python."},
                {"q": "How do you insert COMMENTS in Python code?", "opts": ["# This is a comment", "// This is a comment", "/* This is a comment */", "<!-- This is a comment -->"], "correct": 0, "expl": "Python uses the # symbol for single-line comments."},
                {"q": "What is the correct syntax to output 'Hello World' in Python 3?", "opts": ["print('Hello World')", "echo 'Hello World'", "p('Hello World')", "printf('Hello World')"], "correct": 0, "expl": "print() is the standard function for output in Python 3."},
                {"q": "Which collection is ordered, changeable, and allows duplicate members?", "opts": ["List", "Tuple", "Set", "Dictionary"], "correct": 0, "expl": "Lists are mutable sequences that maintain order and allow duplicates."},
                {"q": "How do you start a while loop in Python?", "opts": ["while x > y:", "while (x > y)", "x > y while {", "while x > y then:"], "correct": 0, "expl": "Python loops do not use parentheses but end with a colon."},
                {"q": "Which statement is used to stop a loop?", "opts": ["break", "stop", "exit", "return"], "correct": 0, "expl": "The break statement terminates the current loop."},
                {"q": "What is the correct way to create a function in Python?", "opts": ["def myFunction():", "create myFunction():", "function myFunction():", "func myFunction():"], "correct": 0, "expl": "def is the keyword used to define a function."}
            ],
            "javascript": [
                {"q": "Which symbol is used for comments in JavaScript?", "opts": ["//", "#", "<!--", "**"], "correct": 0, "expl": "// is used for single line comments in JavaScript."},
                {"q": "Which company developed JavaScript?", "opts": ["Netscape", "Microsoft", "Sun Microsystems", "Oracle"], "correct": 0, "expl": "Netscape is the company that developed JavaScript."},
                {"q": "How do you declare a variable in JavaScript (ES6)?", "opts": ["let myVar;", "variable myVar;", "v myVar;", "var: myVar;"], "correct": 0, "expl": "'let' and 'const' are the modern ways to declare variables in ES6."},
                {"q": "What does DOM stand for?", "opts": ["Document Object Model", "Data Object Model", "Disk Object Model", "Digital Ordinance Model"], "correct": 0, "expl": "DOM stands for Document Object Model."},
                {"q": "Which method outputs a message to the web console?", "opts": ["console.log()", "print()", "log.console()", "System.out.println()"], "correct": 0, "expl": "console.log() is used to print messages to the browser console."},
                {"q": "Which event occurs when the user clicks on an HTML element?", "opts": ["onclick", "onmouseclick", "onchange", "onmouseover"], "correct": 0, "expl": "The onclick event fires when the user clicks on an element."},
                {"q": "How do you create a function in JavaScript?", "opts": ["function myFunction()", "def myFunction()", "function:myFunction()", "create myFunction()"], "correct": 0, "expl": "The function keyword is used to define a function."},
                {"q": "How strictly does '===' compare variables?", "opts": ["Checks both value and type", "Checks only value", "Checks only type", "Converts type before comparing"], "correct": 0, "expl": "'===' is the strict equality operator."},
                {"q": "Which operator is used to assign a value to a variable?", "opts": ["=", "-", "*", "x"], "correct": 0, "expl": "The = operator is used for assignment."},
                {"q": "Is JavaScript the same as Java?", "opts": ["No", "Yes", "Only in name", "They are versions of the same language"], "correct": 0, "expl": "JavaScript and Java are completely different languages with different concepts."}
            ],
            "data structures": [
                {"q": "Which data structure operates on a LIFO (Last In First Out) principle?", "opts": ["Stack", "Queue", "Tree", "Graph"], "correct": 0, "expl": "A Stack follows the LIFO principle."},
                {"q": "What is the time complexity of accessing an element in an array by index?", "opts": ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "correct": 0, "expl": "Array access by index is a constant time operation O(1)."},
                {"q": "Which data structure uses a FIFO (First In First Out) principle?", "opts": ["Queue", "Stack", "Heap", "Hash Map"], "correct": 0, "expl": "A Queue follows the FIFO principle."},
                {"q": "In a binary search tree, which traversal visits nodes in ascending order?", "opts": ["Inorder", "Preorder", "Postorder", "Level-order"], "correct": 0, "expl": "Inorder traversal of a BST yields sorted values."},
                {"q": "What is the worst-case time complexity of QuickSort?", "opts": ["O(n^2)", "O(n log n)", "O(n)", "O(log n)"], "correct": 0, "expl": "QuickSort can degrade to O(n^2) if the pivot selection is poor."},
                {"q": "Which data structure is used for Breadth First Search (BFS)?", "opts": ["Queue", "Stack", "Tree", "Hash Table"], "correct": 0, "expl": "BFS uses a Queue to keep track of nodes to visit."},
                {"q": "Which data structure is best for a priority queue?", "opts": ["Heap", "Array", "Linked List", "Stack"], "correct": 0, "expl": "A Binary Heap is efficient for priority queue operations."},
                {"q": "What is the minimum number of nodes in a binary tree of height 3?", "opts": ["4", "3", "7", "8"], "correct": 0, "expl": "Min nodes = height + 1 (if height starts at 0 for root only? Definitions vary, here assuming root is level 1, height 3 -> 3 nodes minimum). If height is edges, 4."},
                {"q": "Which sorting algorithm is stable?", "opts": ["Merge Sort", "Quick Sort", "Heap Sort", "Selection Sort"], "correct": 0, "expl": "Merge Sort is a stable sorting algorithm."},
                {"q": "What is a Hash Table used for?", "opts": ["Fast lookups (key-value)", "Storing sorted data", "Hierarchical data", "Sequential processing"], "correct": 0, "expl": "Hash Tables provide O(1) average time complexity for lookups."}
            ],
            "c++": [
                {"q": "Which header file is required for input/output in C++?", "opts": ["#include <iostream>", "#include <stdio.h>", "#include <io.h>", "#include <stream>"], "correct": 0, "expl": "iostream is the standard header for C++ input/output."},
                {"q": "How do you create a comment in C++?", "opts": ["// Comment", "# Comment", "<!-- Comment -->", "** Comment"], "correct": 0, "expl": "// denotes a single line comment."},
                {"q": "Which operator is used to access members of a structure/class pointer?", "opts": ["->", ".", ":", "::"], "correct": 0, "expl": "The -> operator is used with pointers to objects."},
                {"q": "What is the correct way to include a standard library header?", "opts": ["<header>", "\"header\"", "{header}", "[header]"], "correct": 0, "expl": "Standard headers are enclosed in angle brackets."},
                {"q": "Which keyword is used to define a class?", "opts": ["class", "struct", "object", "type"], "correct": 0, "expl": "The 'class' keyword is used to define a new class."},
                {"q": "What is a destructor?", "opts": ["A special function called when an object is destroyed", "A function that deletes memory", "An error handler", "A constructor wrapper"], "correct": 0, "expl": "Destructors clean up resources when an object goes out of scope."},
                {"q": "What does 'virtual' keyword indicate?", "opts": ["The function can be overridden in a derived class", "The function is pure", "The variable is constant", "The class is abstract"], "correct": 0, "expl": "Virtual functions allow for polymorphism via overriding."},
                {"q": "How do you allocate memory dynamically in C++?", "opts": ["new", "malloc", "alloc", "create"], "correct": 0, "expl": "'new' is the C++ operator for dynamic allocation."},
                {"q": "What is the output of cout << 5 + 2;", "opts": ["7", "52", "Error", "5 + 2"], "correct": 0, "expl": "The expression evaluates to 7."},
                {"q": "Which loop is guaranteed to execute at least once?", "opts": ["do-while", "while", "for", "foreach"], "correct": 0, "expl": "do-while loops check the condition after the block executes."}
            ],
            "web": [
                {"q": "What does HTML stand for?", "opts": ["Hyper Text Markup Language", "Home Tool Markup Language", "Hyperlinks and Text Markup Language", "Hyper Tool Multi Language"], "correct": 0, "expl": "HTML is the standard markup language for documents designed to be displayed in a web browser."},
                {"q": "Which HTML tag is used to define an internal style sheet?", "opts": ["<style>", "<css>", "<script>", "<link>"], "correct": 0, "expl": "The <style> tag is used to define style information (CSS) for a document."},
                {"q": "Which property is used to change the background color?", "opts": ["background-color", "color", "bgcolor", "background"], "correct": 0, "expl": "background-color sets the background color of an element."},
                {"q": "How do you make a list that lists its items with squares?", "opts": ["list-style-type: square;", "list-type: square;", "list: square;", "list-style: square;"], "correct": 0, "expl": "list-style-type controls the marker of the list items."},
                {"q": "Which HTML attribute specifies an alternate text for an image?", "opts": ["alt", "title", "src", "longdesc"], "correct": 0, "expl": "The alt attribute provides alternative text for screen readers and when the image fails to load."},
                {"q": "What does CSS stand for?", "opts": ["Cascading Style Sheets", "Colorful Style Sheets", "Computer Style Sheets", "Creative Style Sheets"], "correct": 0, "expl": "CSS describes how HTML elements are to be displayed on screen."},
                {"q": "Which HTML element is the container for all other HTML elements?", "opts": ["<html>", "<body>", "<head>", "<!DOCTYPE html>"], "correct": 0, "expl": "The <html> tag represents the root of an HTML document."},
                {"q": "How do you select an element with id 'demo'?", "opts": ["#demo", ".demo", "demo", "*demo"], "correct": 0, "expl": "The hash (#) selector selects elements with a specific id."},
                {"q": "Which property is used to change the font of an element?", "opts": ["font-family", "font-style", "font-weight", "text-style"], "correct": 0, "expl": "font-family specifies the font for an element."},
                {"q": "How can you make a numbered list?", "opts": ["<ol>", "<ul>", "<dl>", "<list>"], "correct": 0, "expl": "<ol> defines an ordered list."}
            ],
            "sql": [
                {"q": "What does SQL stand for?", "opts": ["Structured Query Language", "Strong Question Language", "Structured Question Language", "Standard Query Language"], "correct": 0, "expl": "SQL is the standard language for relational database management systems."},
                {"q": "Which statement is used to extract data from a database?", "opts": ["SELECT", "GET", "EXTRACT", "OPEN"], "correct": 0, "expl": "SELECT is used to query data from a database."},
                {"q": "Which statement is used to update data in a database?", "opts": ["UPDATE", "SAVE", "MODIFY", "SAVE AS"], "correct": 0, "expl": "UPDATE checks for existing records and modifies them."},
                {"q": "Which statement is used to delete a table?", "opts": ["DROP TABLE", "DELETE TABLE", "REMOVE TABLE", "STOP TABLE"], "correct": 0, "expl": "DROP TABLE removes the table definition and all data."},
                {"q": "How do you select a column named 'FirstName' from a table named 'Persons'?", "opts": ["SELECT FirstName FROM Persons", "EXTRACT FirstName FROM Persons", "SELECT Persons.FirstName", "GET FirstName FROM Persons"], "correct": 0, "expl": "Standard SQL syntax for selection."},
                {"q": "With SQL, how do you select all the columns from a table named 'Persons'?", "opts": ["SELECT * FROM Persons", "SELECT [all] FROM Persons", "SELECT Persons", "SELECT *.Persons"], "correct": 0, "expl": "* is the wildcard for all columns."},
                {"q": "Which SQL keyword is used to sort the result-set?", "opts": ["ORDER BY", "SORT BY", "ORDER", "SORT"], "correct": 0, "expl": "ORDER BY is used to sort results in ascending or descending order."},
                {"q": "Which operator is used to search for a specified pattern in a column?", "opts": ["LIKE", "FROM", "GET", "SEARCH"], "correct": 0, "expl": "LIKE is used in a WHERE clause to search for a specified pattern."},
                {"q": "Which SQL statement is used to insert new data in a database?", "opts": ["INSERT INTO", "INSERT NEW", "ADD RECORD", "ADD NEW"], "correct": 0, "expl": "INSERT INTO is the standard command for adding records."},
                {"q": "How can you return only unique values?", "opts": ["SELECT DISTINCT", "SELECT UNIQUE", "SELECT DIFFERENT", "SELECT ONE"], "correct": 0, "expl": "DISTINCT eliminates duplicate rows from the results."}
            ]
        }
        
        # Normalize topic to find matches
        normalized_topic = topic.lower()
        selected_questions = []
        
        # Find best matching topic
        match_key = next((k for k in topic_questions.keys() if k in normalized_topic), None)
        
        if match_key:
            # Get questions and SHUFFLE them
            candidate_questions = topic_questions[match_key].copy()
            random.shuffle(candidate_questions)
            
            # Take as many as needed (cycle if not enough)
            for i in range(num_questions):
                q_data = candidate_questions[i % len(candidate_questions)]
                
                # Shuffle options too for extra variety!
                opts = q_data["opts"].copy()
                correct_val = q_data["opts"][q_data["correct"]]
                random.shuffle(opts)
                new_correct_idx = opts.index(correct_val)
                
                selected_questions.append({
                    "id": i + 1,
                    "question_text": q_data["q"],
                    "options": opts,
                    "correct_option": new_correct_idx,
                    "explanation": q_data["expl"]
                })
        else:
            # Generic fallback with Randomization
            concepts = ["Core Principle", "Standard Methodology", "Best Practice", "Performance metric", "Security protocol", "Architecture pattern"]
            
            for i in range(num_questions):
                concept = random.choice(concepts)
                selected_questions.append({
                    "id": i + 1,
                    "question_text": f"Which of the following describes a {concept.lower()} of {topic}? (Question {i+1})",
                    "options": [
                        f"{concept} A related to {topic}",
                        f"{concept} B related to {topic}",
                        f"{concept} C related to {topic}",
                        f"Irrelevant option"
                    ],
                    "correct_option": 0,
                    "explanation": f"This option represents a standard aspect of {topic}."
                })
            
        return {
            "title": f"{topic} Skill Assessment",
            "description": f"Test your knowledge of {topic} concepts and best practices.",
            "questions": selected_questions
        }
    
    def analyze_learning_behavior(
        self,
        behavior_data: Dict
    ) -> Dict:
        """Analyze learning behavior and provide insights"""
        
        behavior_json = json.dumps(behavior_data, indent=2)
        
        prompt = f"""Analyze this student's learning behavior data and provide insights:

{behavior_json}

Identify patterns, strengths, areas for improvement, and personalized recommendations.
Format as JSON:
{{
  "insights": ["Insight 1", "Insight 2"],
  "strengths": ["Strength 1", "Strength 2"],
  "improvements": ["Area 1", "Area 2"],
  "recommendations": ["Recommendation 1", "Recommendation 2"]
}}"""
        
        return self._call_gemini(prompt)
    
    def _call_gemini(self, prompt: str) -> Dict:
        """Call Gemini API with error handling"""
        
        if not self.model:
            return self._fallback_response(prompt)
        
        try:
            response = self.model.generate_content(prompt)
            text = response.text
            
            # Try to parse as JSON
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                # Attempt to find JSON in markdown
                import re
                json_match = re.search(r'\{.*\}', text, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group(0))
                return self._fallback_response(prompt)
                
        except Exception as e:
            print(f"Gemini API Error: {str(e)}")
            return self._fallback_response(prompt)

    def generate_session_summary(self, interactions: List[Dict]) -> Dict[str, Any]:
        """Generate a summary of the learning session"""
        if not self.model or not interactions:
            return {
                "summary": "Session completed.",
                "key_concepts": [],
                "duration_minutes": 0
            }
            
        prompt = f"""
        Analyze these user interactions from a learning session and provide a summary:
        {json.dumps(interactions, indent=2)}
        
        Return JSON Key-Value pairs:
        {{
            "summary_text": "Brief natural language summary of what was learned/done.",
            "key_concepts_learned": ["Concept 1", "Concept 2"],
            "suggestions": "What to focus on next"
        }}
        """
        
        try:
            response = self.model.generate_content(prompt)
            if response.text:
                text = response.text.replace('```json', '').replace('```', '')
                import re
                json_match = re.search(r'\{.*\}', text, re.DOTALL)
                if json_match:
                     return json.loads(json_match.group(0))
                return json.loads(text)
        except:
            pass
            
        return {
            "summary_text": "Learning session recorded.",
            "key_concepts_learned": [],
            "suggestions": "Continue practicing."
        }
    
    def _fallback_response(self, prompt: str) -> Dict:
        """Generate fallback response when API is unavailable"""
        
        if 'recommend' in prompt.lower():
            return {
                "recommendations": [
                    {
                        "title": "Introduction to Programming",
                        "reasoning": "Great starting point for beginners",
                        "learningStyleMatch": 85,
                        "difficulty": "BEGINNER",
                        "estimatedDuration": 30
                    }
                ]
            }
        elif 'learning path' in prompt.lower():
            return {
                "weeks": [
                    {
                        "week": 1,
                        "topics": ["Basics", "Fundamentals"],
                        "resources": ["Online tutorials", "Documentation"],
                        "milestone": "Complete fundamentals",
                        "learningStyleTips": "Practice regularly"
                    }
                ]
            }
        else:
            return {
                'text': 'AI service temporarily unavailable. Using default recommendations.'
            }
