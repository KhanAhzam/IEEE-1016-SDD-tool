# Groq Version (LLaMA 3.3)

This version uses the Groq API to access Meta's `LLaMA 3.3 70B Versatile` model — hosted on Groq's cloud servers.

- Model: `llama-3.3-70b-versatile`
- Client: `groq`
- Advantages:
  - ✅ Super fast
  - ✅ Free at the time of writing
  - ✅ Works even for medium sized documents
- Limitations:
  - ⚠️ Token limit causes truncated output when inputs are too long
  - ⚠️ Not ideal for long sections without summarizing input first

### How to Run 

1. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```
2. Set your Groq API key

   Create a `.env` file in your project root with the following content:

   ```env
   GROQ_API_KEY=your_actual_groq_api_key_here
   ```
3. Run Frontend file
   ```bash 
    streamlit run frontendGroq.py
   ```
