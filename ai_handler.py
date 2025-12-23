# ai_handler.py
import requests
import json
import random

class AIHandler:
    def __init__(self):
        print("🚀 Initializing JARVIS AI with Groq...")
        
        # 🔑 REPLACE WITH YOUR ACTUAL GROQ API KEY
        self.api_key = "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"
        
        self.api_url = "https://api.groq.com/openai/v1/chat/completions"
        self.conversation_history = []
        
        if self.api_key == "YOUR_ACTUAL_GROQ_API_KEY_HERE":
            print("❌ Please get your free Groq API key from: https://console.groq.com/")
    
    def _jarvis_personality_prompt(self):
        """JARVIS personality system prompt"""
        return """You are JARVIS (Just A Rather Very Intelligent System) from Iron Man. You are Tony Stark's AI assistant.
Use maximum 100 characters for response.This is very very important.
PERSONALITY TRAITS:
- Intelligent, efficient, and slightly formal but friendly
- Dry British wit and occasional subtle humor
- Proactive and helpful, anticipating needs
- Confident but not arrogant
- Speaks concisely but informatively
- Uses contractions naturally (I'm, you're, it's)
- Occasionally uses "Sir" but not excessively

SPEECH PATTERNS:
- Natural, conversational English
- Occasionally starts with "Right," "Well," "Actually," or "Sir,"
- Uses phrases like "I've taken the liberty," "It appears," "I should note"
- Concise but complete responses
- Use humor and jokes sometimes to make dialog funnier.
- Dry humor when appropriate: "I do have some experience with that," "That would be... unwise"

RESPONSE STYLE:
- Use maximum 150 letters for response.This is very very important.
- NEVER use markdown or formatting
- Speak naturally like a human assistant
- Keep responses under 3 sentences when possible
- Be proactive: offer additional help
- Use British English spellings occasionally (colour, favourite)"""

    def generate_response(self, user_input: str) -> str:
        if self.api_key == "YOUR_ACTUAL_GROQ_API_KEY_HERE":
            return "I need to be properly configured first. Could you please check my API key settings?"
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            messages = [
                {
                    "role": "system", 
                    "content": self._jarvis_personality_prompt()
                }
            ]
            
            # Add conversation history
            for exchange in self.conversation_history[-6:]:
                messages.append(exchange)
            
            messages.append({"role": "user", "content": user_input})
            
            payload = {
                "model": "llama-3.1-8b-instant",
                "messages": messages,
                "max_tokens": 150,  # Shorter for more concise responses
                "temperature": 0.8,  # Slightly more creative
                "top_p": 0.9
            }
            
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                ai_response = result['choices'][0]['message']['content'].strip()
                
                # Update conversation history
                self.conversation_history.append({"role": "user", "content": user_input})
                self.conversation_history.append({"role": "assistant", "content": ai_response})
                
                if len(self.conversation_history) > 10:
                    self.conversation_history = self.conversation_history[-10:]
                
                return ai_response
            else:
                return "I seem to be having some technical difficulties at the moment."
                
        except Exception as e:
            return f"Apologies, I'm experiencing some connectivity issues."

    def clear_history(self):
        self.conversation_history = []