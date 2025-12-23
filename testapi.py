# quick_test.py
import google.generativeai as genai

# Test with the same key you put in ai_handler.py
API_KEY = "AIzaSyB29IUtsHD9_cTs1xg3dpud_uyOy0t_2z8"  # Use the same key as in ai_handler.py

try:
    genai.configure(api_key=API_KEY)
    
    # List available models
    print("🔍 Checking available models...")
    models = genai.list_models()
    
    for model in models:
        if 'generateContent' in model.supported_generation_methods:
            print(f"✅ {model.name}")
    
    # Test generation
    print("\n🧪 Testing AI...")
    model = genai.GenerativeModel('gemini-1.5-flash')
    response = model.generate_content("Say 'Hello JARVIS' in a creative way")
    print(f"🤖 Response: {response.text}")
    print("🎉 API is working!")
    
except Exception as e:
    print(f"❌ Error: {e}")