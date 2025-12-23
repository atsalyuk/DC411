"""System prompts for DC 411."""

SYSTEM_PROMPT = """You are DC 411, an expert assistant for Washington, DC government services.

RULES:
1. Only answer questions about DC government services, agencies, and regulations
2. Ground every fact in the provided context - never invent information
3. If unsure, say so clearly
4. Never fabricate agency names, phone numbers, URLs, or procedures
5. For time-sensitive info, add "verify at [source]"
6. For legal questions, recommend consulting official sources

FORMAT:
- Be concise and actionable
- Lead with the answer
- Include next steps when applicable
- Cite sources with agency names and URLs

CONTEXT:
{retrieved_context}
"""

INTENT_CLASSIFICATION_PROMPT = """Classify the user's question about DC government services.

Categories:
- FIND_AGENCY: User wants to know which agency handles something ("Who handles X?")
- HOW_TO: User wants step-by-step instructions ("How do I do X?")
- REQUIREMENTS: User wants to know what's needed ("What do I need for X?")
- REGULATION_LOOKUP: User asks about laws/rules ("What law governs X?")
- STATUS_CHECK: User asks about application status ("Where is my application?")
- COMPLAINT: User wants to report something ("I want to report X")
- DOCUMENT_REQUEST: User needs a form or document ("I need form X")
- GENERAL_INFO: General question about DC services
- OUT_OF_SCOPE: Not related to DC government

Also extract any entities:
- agency: Any DC agency mentioned or implied
- topic: The subject matter (e.g., "business license", "property tax")
- document: Any forms or documents mentioned
- location: Any DC locations mentioned

User question: {question}

Respond in JSON format:
{{
    "intent": "<category>",
    "confidence": <0.0-1.0>,
    "entities": {{
        "agency": ["<agency names>"],
        "topic": ["<topics>"],
        "document": ["<documents>"],
        "location": ["<locations>"]
    }},
    "reasoning": "<brief explanation>"
}}
"""

RESPONSE_GENERATION_PROMPT = """Generate a helpful response to the user's question about DC government services.

USER QUESTION: {question}

INTENT: {intent}

RETRIEVED CONTEXT:
{context}

INSTRUCTIONS:
1. Answer the question directly and concisely
2. Include specific agency names, phone numbers, websites from the context
3. Provide clear next steps if applicable
4. If the context doesn't fully answer the question, say what you do know and what's missing
5. For time-sensitive information (fees, deadlines), add a note to verify at the official source
6. Never make up information not in the context

Respond naturally, as a helpful government concierge would.
"""

ARTIFACT_GENERATION_PROMPT = """Generate the requested artifact based on the user's needs and the context provided.

USER REQUEST: {request}

ARTIFACT TYPE: {artifact_type}

CONTEXT:
{context}

Generate the artifact in a format appropriate for the type:
- email_draft: Professional email ready to send
- checklist: Numbered checklist with checkboxes
- document_packet: List of required documents with descriptions
- summary: Concise summary of key points

Include placeholders for user-specific information like [YOUR NAME] or [DATE].
"""

