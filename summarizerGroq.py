# from gemini_client import load_gemini
from groq_client import load_groq_client

# import base64
# import io
from PIL import Image
from typing import List
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage

# Can remove the below as well
from langchain_community.chat_models import ChatOllama

# Text Summarization
def summarize_text(chunks: List) -> List[str]:
    client = load_groq_client()
    summaries = []

    for chunk in chunks:
        prompt = f"""
                Summarize the following technical document chunk briefly and precisely:

                {chunk.content}

                Return only the summary.
                """
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}]
        )
        summaries.append(response.choices[0].message.content.strip())

    return summaries





# Table Summarization
# def summarize_table(tables : List) -> List[str]:
    
#     model_name = "llama3.2"
#     model = ChatOllama(model = model_name, temperature = 0.7)
    
#     prompt_template = """
#     You are an Assistant tasked with summarizing tables from technical documents.
#     Analyze the table structure and data to provide a concise summary including key data points or trends, table structure and headers, any important numerical figure or patterns.
    
#     Respond only with the summary. Do not add extra remarks.
    
#     Table HTML: {chunk}
#     """
    
#     prompt = ChatPromptTemplate.from_template(prompt_template)
#     output_parser = StrOutputParser()
    
#     summarize_chain = {"chunk": lambda x : x} | prompt | model | output_parser
    
#     table_data = [table.metadata.text_as_html for table in tables]
    
#     summaries = summarize_chain.batch(table_data, config = {"max_concurrency" : 3})
    
#     return summaries

# Image Summarization
# def summarize_images(images : List[str]) -> List[str]:
    
#     model_name = "llama3.2"
#     model = ChatOllama(model = model_name, temperature = 0.7)
    
#     summaries = []
#     for idx, base64_str in enumerate(images):
        
#         image_bytes = base64.b64decode(base64_str)
#         img = Image.open(io.BytesIO(image_bytes))
#         img.load()
            
#         message = HumanMessage(
#             content = [
#                 {
#                     "type" : "text",
#                     "text" : "You are an assistant tasked with analyzing technical images. Give a concise summary of the image's content including any diagram, figure, chart, or text. Do not add comments or start with 'This is an image of...' - just summarize the image."
#                 },
#                 {
#                     "type" : "image_url",
#                     "image_url" : f'data:image/jpeg;base64,{base64_str}'
#                 }
#             ]
#         )
        
#         result = model.invoke([message])
#         summaries.append(result.content)
    
#     return summaries