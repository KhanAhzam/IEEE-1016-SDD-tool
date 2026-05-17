from unstructured.partition.pdf import partition_pdf
from unstructured.chunking.title import chunk_by_title
from unstructured.chunking.basic import chunk_elements
from unstructured.documents.elements import Table, Image
from typing import List, Dict, Any
from dataclasses import dataclass
import re

@dataclass
class ProcessedChunk:
    content: str
    chunk_type: str
    element_type: str  # 'Title', 'Table', etc.
    page_number: int
    chunk_id: str
    metadata: Dict[str, Any]
    section_hierarchy: List[str] = None

class Chunking:
    
    def __init__(self, pdf_path : str):
        self.pdf_path = pdf_path
        
        self.elements = []
        self.tables = []
        self.images = []
        self.section_chunks = []
        self.recursive_chunks = []
        self.title_based_chunks = []
        
    def extract_elements(self, strategy : str = "fast") -> List:

        extract_params = {
            'filename': self.pdf_path,
            'strategy': 'fast',
            'pdf_infer_table_structure': True,
            'infer_table_structure': True,
        }
        
        try:
            self.elements = partition_pdf(**extract_params)
            return self.elements
        except Exception as e:
            self.elements = partition_pdf(
                filename=self.pdf_path,
                strategy='fast',
                infer_table_structure=True,
            )
            return self.elements
    
    def section_chunking(self) -> List[ProcessedChunk]:
        
        if not self.elements:
            self.elements = self.extract_elements()
        
        chunks = []
        current_section = None
        current_content = []
        section_hierarchy = []
        
        for i, element in enumerate(self.elements):
            element_type = type(element).__name__
            
            if element_type == 'Title':
                if current_section and current_content:
                    chunk = ProcessedChunk(
                        content = '\n'.join(current_content),
                        chunk_type = 'section',
                        element_type = 'Section',
                        page_number = element.metadata.page_number,
                        chunk_id = f'section_{len(chunks)}',
                        metadata = {
                            'section_title' : str(current_section),
                            'section_level' : self._infer_section_level(str(current_section))
                        },
                        section_hierarchy = section_hierarchy.copy()
                    )
                    chunks.append(chunk)
                
                current_section = element
                current_content = [str(element)]
                
                # Updating section hierarchy
                section_level = self._infer_section_level(str(element))
                section_hierarchy = section_hierarchy[:section_level - 1] + [str(element)]
            
            else:
                if current_section:
                    current_content.append(str(element))
                else:
                    if not chunks:
                        current_section = "Introduction"
                        current_content = [str(element)]
                        
        if current_section and current_content:
            chunk = ProcessedChunk(
                content = '\n'.join(current_content),
                chunk_type = 'section',
                element_type = 'Section',
                page_number = element.metadata.page_number,
                chunk_id = f'section_{len(chunks)}',
                metadata = {
                    'section_title' : str(current_section),
                    'section_level' : self._infer_section_level(str(current_section))
                },
                section_hierarchy = section_hierarchy.copy()
            )
            chunks.append(chunk)
            
        self.section_chunks = chunks
        return chunks
    
    # Title based Chunking with Overlapping
    def title_chunking(self) -> List[ProcessedChunk]:
        
        if not self.elements:
            self.elements = self.extract_elements()
        
        try :
            chunked_elements = chunk_by_title(
                elements = self.elements,
                max_characters = 800,
                new_after_n_chars = 400,
                overlap = 150,
                overlap_all = True
            )
            
            chunks = []
            for i, element in enumerate(chunked_elements):
                    
                chunk = ProcessedChunk(
                    content = str(element),
                    chunk_type = 'title',
                    element_type = type(element).__name__,
                    page_number = element.metadata.page_number,
                    chunk_id = f'title_chunk_{i}',
                    metadata = {
                        'original_elements' : getattr(element.metadata, 'orig_elements', 0)
                    }
                )
                chunks.append(chunk)
            
            self.title_based_chunks = chunks
            return chunks
        
        except Exception as e:
            print("Exception : ", e)
            return []
        
    def extract_tables(self) -> List:
        
        if not self.elements:
            self.elements = self.extract_elements(strategy = "fast")
        
        tables = []
        
        for el in self.elements:
            if isinstance(el, Table):
                tables.append(el)
        
        self.tables = tables
        return tables
    
    def extract_images(self) -> List:
        
        if not self.elements:
            self.elements = self.extract_elements(strategy = "fast")
        
        images = []
        
        for el in self.elements:
            if isinstance(el, Image):
                images.append(el.metadata.image_base64)
        
        self.images = images
        return images
    
    def _infer_section_level(self, title : str) -> int:
        
        if re.match(r'^\d+\.\d+\.\d+', title):
            return 3
        elif re.match(r'^\d+\.\d+', title):
            return 2
        elif re.match(r'^\d+\.', title):
            return 1
        
        sections_1016 = ['introduction', 'design overview', 'system architecture', 'detailed design', 'human interface design', 'requirements traceability', 'appendices', 'appendix']
        
        if any(section in title.lower().strip() for section in sections_1016):
            return 1
        
        if title.isupper():
            return 1
        elif title.istitle():
            return 2
        else:
            return 3