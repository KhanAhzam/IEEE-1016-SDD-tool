# from gemini_client import load_gemini
from groq_client import load_groq_client

from typing import List, Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from helper_functions import cleaner

def retrieve_topic(retriever):
    docs = retriever.get_relevant_documents("SDD overview")
        
    docs = [doc for doc in docs if 'Table' not in str(type(doc))]
    
    if not docs:
        return []

    content_sample = " ".join([
        doc.page_content if hasattr(doc, "page_content") else str(doc)
        for doc in docs[:3]
    ])

    client = load_groq_client()
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": f"""
                                You are analyzing a Software Design Document (SDD).
                                Based on the following content, extract 3 distinct key topics, each 2-5 words.

                                Separate them using commas, and do not include any explanation or formatting.
                                Just give the names of topics.

                                Content:
                                {content_sample}
                            """
            }
        ]
    )

    raw_output = response.choices[0].message.content.strip()
    print("Topics returned by Groq:", raw_output)

    # Return as list
    return [t.strip() for t in raw_output.split(",") if t.strip()]
    


def retrieve_relevant_content(retriever, heading : str) -> List:
    """
    Args : 
        retriever -> embedding vectorstore object to extract pdf content
        heading -> list of missing sections in the pdf
    """
    
    docs = retriever.get_relevant_documents(heading)
    
    content = []
    
    for doc in docs:
        if 'Table' in str(type(doc)):
            continue
        else:
            content.append(doc)
            
    return content



def generate_text(heading: str, topic, content: List) -> str:
    client = load_groq_client()
    content_str = "\n".join([doc.page_content if hasattr(doc, "page_content") else str(doc) for doc in content])

    prompt = f"""
            You are a Technical Assistant writing a Software Design Document (SDD) section.
            Do not write explanations like "Let me start..." or "The user asked me to..." or "Okay,...".
            Just write formal, direct content for this section.

            Topic: {topic}
            Section Heading: {heading}

            Relevant Content:
            {content_str}

            Write a concise, technical section matching the heading. Do not add extra remarks or headings.
            """

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content.strip()



def run_generate(retriever, headings : List) -> List[Dict[str, str]]:
    """
    Args :
        retriever -> embedding vectorstore object to extract pdf content
        headings -> list of missing sections in the pdf
    """
    
    topic = retrieve_topic(retriever)
    result = []
    result.append(topic)
    headings = cleaner(headings)
    for heading in headings:
        content = retrieve_relevant_content(retriever, heading)
        generated_text = generate_text(heading, topic, content)
        data = {
            'heading' : heading,
            'generated_text' : generated_text
        }
        result.append(data)
        
    return result



def retrieve_existing_content(retriever, sections : List, headings : List) -> List[Dict[str, str]]:
    """
    Args : 
        retriever -> embedding vectorstore object to extract pdf content
        sections -> list of all the sections needed to be present in a IEEE 1016 compilant pdf
        headings -> list of all missing sections in the pdf
    """
    
    sections = cleaner(sections)
    headings = cleaner(headings)
    headings_present_in_pdf = []
    result = []
    for i in range(len(sections)):
        if sections[i] not in headings:
            headings_present_in_pdf.append(i)
    
    for heading in headings_present_in_pdf:
        content = retrieve_relevant_content(retriever, heading)
        data = {
            'heading' : heading,
            'available_content' : content
        }
        result.append(data)
    
    return result