import fitz  # PyMuPDF
import chromadb
import re
from typing import List, Dict, Tuple, Set
from sentence_transformers import SentenceTransformer
from typing import Union

class SentenceTransformerEmbeddingFunction:
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        
    def __call__(self, input: Union[str, List[str]]) -> List[List[float]]:
        if isinstance(input, str):
            input = [input]
        return self.model.encode(input).tolist()
    
    def name(self):
        return "sentence_transformer"

class SDDTOCComparator:
    def __init__(self, pdf_path: str, chromadb_collection_name: str = "ieee_1016_Structure"):
        self.pdf_path = pdf_path
        self.collection_name = chromadb_collection_name
        self.embedding_fx = SentenceTransformerEmbeddingFunction()
        self.client = chromadb.Client()
        
        # IEEE 1016 structure for reference
        self.ieee_1016_structure = {
            "1. Introduction": [
                "1.1 Purpose",
                "1.2 Scope",
                "1.3 Overview",
                "1.4 Definitions",
            ],
            "2. System Overview" : [],
            "3. System Architecture": [
                "3.1 Architectural Design",
                "3.2 Decomposition Description",
                "3.3 Design Rationale"
            ],
            "4. Data Design": [
                "4.1 Data Description", 
                "4.2 Data Dictionary"
            ],
            "5. Design Views": [
                "5.1 Context View",
                "5.2 Composition View",
                "5.3 Logical View",
                "5.4 Dependency View",
                "5.5 Information View",
                "5.6 Interface View"
            ],
            "6. Human Interface Design": [
                "6.1 Overview of User Interface",
                "6.2 Objects and Actions"
            ],
            "7. Requirements Matrix": [],
            "8. Appendices": []
        }
        
    def setup_chromadb(self):
        """Setting-up ChromaDB with IEEE 1016 structure"""
        
        try:
            # If collection exists then use that
            collection = self.client.get_collection(
                name=self.collection_name,
                embedding_function=self.embedding_fx
            )
            # print(f"Using existing collection: {self.collection_name}")
        except:
            # Creating new collection if it doesn't exist
            collection = self.client.create_collection(
                name=self.collection_name,
                embedding_function=self.embedding_fx
            )
            # print(f"Created new collection: {self.collection_name}")
            
            # Add IEEE 1016 structure
            self._populate_chromadb(collection)
            
        return collection
    
    def _populate_chromadb(self, collection):
        
        ids = []
        docs = []
        metas = []
        
        for main_heading, subheadings in self.ieee_1016_structure.items():
            # main headings
            main_id = f"id_{main_heading.replace(' ', '_').replace('.', '_')}"
            ids.append(main_id)
            docs.append(main_heading.strip())
            metas.append({"type": "main", "parent": "root"})
            
            # subheadings
            for sub in subheadings:
                sub_id = f"id_{sub.replace(' ', '_').replace('.', '_')}"
                ids.append(sub_id)
                docs.append(sub.strip())
                metas.append({"type": "sub", "parent": main_heading.strip()})
        
        # Filtering valid entries
        valid_docs = []
        valid_ids = []
        valid_metas = []
        
        for doc, id_, meta in zip(docs, ids, metas):
            if isinstance(doc, str) and doc.strip():
                valid_docs.append(doc)
                valid_ids.append(id_)
                valid_metas.append(meta)
        
        # Adding final collection to ChromaDB
        collection.add(documents=valid_docs, ids=valid_ids, metadatas=valid_metas)
        # print(f"Added {len(valid_docs)} items to ChromaDB")
    
    def extract_pdf_toc(self) -> List[Dict]:
        """Extract TOC from PDF with better parsing for SDD documents"""
        
        doc = fitz.open(self.pdf_path)
        toc_items = []
        
        # Method 1: Try built-in TOC
        try:
            builtin_toc = doc.get_toc()
            if builtin_toc:
                # print(f"Found {len(builtin_toc)} items in built-in TOC")
                for level, title, page in builtin_toc:
                    toc_items.append({
                        'title': title.strip(),
                        'page': page,
                        'level': level,
                        'source': 'builtin'
                    })
        except:
            pass
        
        # Method 2: Parse TOC pages for SDD-specific patterns
        if not toc_items:
            toc_items = self._parse_sdd_toc_pages(doc)
        
        doc.close()
        return toc_items
    
    def _parse_sdd_toc_pages(self, doc) -> List[Dict]:
        """Parse TOC pages specifically for SDD documents"""
        
        toc_items = []
        
        # Look for TOC in first 10 pages
        for page_num in range(min(10, len(doc))):
            page = doc[page_num]
            text = page.get_text()
            
            # Check if this looks like a TOC page
            if self._is_toc_page(text):
                # print(f"Found TOC on page {page_num + 1}")
                items = self._extract_toc_items_from_text(text)
                toc_items.extend(items)
        
        return toc_items
    
    def _is_toc_page(self, text: str) -> bool:
        """Check if page contains TOC"""
        
        text_lower = text.lower()
        toc_indicators = [
            'table of contents',
            'contents',
            'index',
            'introduction',
            'design view',
            'appendices'
        ]
        
        # Check for TOC indicators and typical SDD section patterns
        has_toc_indicator = any(indicator in text_lower for indicator in toc_indicators)
        has_numbering = bool(re.search(r'\d+\.\d+', text))
        has_page_numbers = bool(re.search(r'\d+$', text, re.MULTILINE))
        
        return has_toc_indicator and (has_numbering or has_page_numbers)
    
    def _extract_toc_items_from_text(self, text: str) -> List[Dict]:
        """Extract TOC items from text using SDD-specific patterns"""
        
        items = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Skipping headers
            if line.lower() in ['table of contents', 'contents', 'index']:
                continue
            
            # Pattern matching for SDD TOC entries
            item = self._parse_sdd_toc_line(line)
            if item:
                items.append(item)
        
        return items
    
    def _parse_sdd_toc_line(self, line: str) -> Dict:
        """Parse a single TOC line for SDD format"""
        
        # Common SDD TOC patterns:
        # "1. Introduction .... 5"
        # "1.1 Purpose ... 6"
        # "Design Views ... 25"
        # "Appendices 45"
        
        patterns = [
            # Pattern 1: "1. Section Name .... Page"
            r'^(\d+\.\d*)\s+(.+?)\s*\.{3,}\s*(\d+)\s*$',
            # Pattern 2: "1. Section Name Page"
            r'^(\d+\.\d*)\s+(.+?)\s+(\d+)\s*$',
            # Pattern 3: "Section Name .... Page"
            r'^(.+?)\s*\.{3,}\s*(\d+)\s*$',
            # Pattern 4: "Section Name Page"
            r'^(.+?)\s+(\d+)\s*$'
            # Patter 5: "Title" (no section number and no page)
            r'^(?:([\d\.]+)\s+(.+)|(.+?)\s*\.{3,}\s*(\d+))$'
        ]
        
        for pattern in patterns:
            match = re.match(pattern, line)
            if match:
                groups = match.groups()
                
                if len(groups) == 3:
                    section_num, title, page = groups
                    full_title = f"{section_num} {title}".strip()
                    level = len(section_num.split('.'))
                else:
                    title, page = groups
                    full_title = title.strip()
                    level = 1
                
                # Only include if it looks like a valid section
                if self._is_valid_section(full_title):
                    return {
                        'title': full_title,
                        'page': int(page) if page.isdigit() else None,
                        'level': level,
                        'source': 'parsed'
                    }
        
        return None
    
    def _is_valid_section(self, title: str) -> bool:
        """Check if title looks like a valid section"""
        title_lower = title.lower()
        
        # Skip obvious non-sections
        skip_patterns = [
            'page', 'figure', 'table', 'list of', 'acknowledgment'
        ]
        
        if any(skip in title_lower for skip in skip_patterns):
            return False
        
        # Must have some content
        if len(title.strip()) < 3:
            return False
        
        return True
    
    def get_chromadb_sections(self) -> List[str]:

        collection = self.setup_chromadb()
        results = collection.get()
        
        sections = []
        for doc in results['documents']:
            if doc:
                sections.append(doc.strip())
        
        return sections
    
    def normalize_section_title(self, title: str) -> str:
        """Normalize section titles for comparison"""
        
        # Remove extra spaces, convert to lowercase
        normalized = re.sub(r'\s+', ' ', title.lower().strip())
        
        # Remove common variations
        normalized = re.sub(r'[^\w\s]', '', normalized)  # Remove punctuation
        normalized = re.sub(r'\b(and|or|the|a|an)\b', '', normalized)  # Remove articles
        normalized = re.sub(r'\s+', ' ', normalized).strip()  # Clean spaces
        
        return normalized
    
    def find_missing_sections(self) -> Tuple[List[str], List[str]]:
        """Find missing sections in PDF TOC compared to ChromaDB structure"""
        
        # Get PDF TOC
        pdf_toc = self.extract_pdf_toc()
        pdf_sections = [item['title'] for item in pdf_toc]
        
        # Get ChromaDB sections
        chromadb_sections = self.get_chromadb_sections()
        
        # print(f"PDF TOC has {len(pdf_sections)} sections")
        # print(f"ChromaDB has {len(chromadb_sections)} sections")
        
        # Normalize for comparison
        pdf_normalized = {self.normalize_section_title(s): s for s in pdf_sections}
        chromadb_normalized = {self.normalize_section_title(s): s for s in chromadb_sections}
        
        # Find missing sections
        missing_in_pdf = []
        missing_in_chromadb = []
        
        # Sections in ChromaDB but not in PDF
        for norm_title, original_title in chromadb_normalized.items():
            if norm_title not in pdf_normalized:
                # Check for partial matches
                if not any(norm_title in pdf_norm or pdf_norm in norm_title 
                          for pdf_norm in pdf_normalized.keys()):
                    missing_in_pdf.append(original_title)
        
        # Sections in PDF but not in ChromaDB
        for norm_title, original_title in pdf_normalized.items():
            if norm_title not in chromadb_normalized:
                # Check for partial matches
                if not any(norm_title in chromadb_norm or chromadb_norm in norm_title 
                          for chromadb_norm in chromadb_normalized.keys()):
                    missing_in_chromadb.append(original_title)
        
        return missing_in_pdf, missing_in_chromadb
    
    def compare_and_report(self) -> Dict[str, List[str]]:
        """Main function to compare PDF TOC with ChromaDB and return missing sections"""
        
        # print("Starting SDD TOC comparison...")
        # print(f"PDF: {self.pdf_path}")
        # print(f"ChromaDB Collection: {self.collection_name}")
        
        # Find missing sections
        missing_in_pdf, missing_in_chromadb = self.find_missing_sections()
        chromadb_sections = self.get_chromadb_sections()
        
        # Prepare result
        result = {
            'missing_in_pdf': missing_in_pdf,
            'missing_in_chromadb': missing_in_chromadb,
            'chromadb_sections' : chromadb_sections
        }
        
        # # Print results
        # print("\n" + "="*50)
        # print("MISSING SECTIONS ANALYSIS")
        # print("="*50)
        
        # print(f"\nSections in IEEE 1016 standard but MISSING in PDF ({len(missing_in_pdf)}):")
        # for section in missing_in_pdf:
        #     print(f"  - {section}")
        
        # print(f"\nSections in PDF but NOT in IEEE 1016 standard ({len(missing_in_chromadb)}):")
        # for section in missing_in_chromadb:
        #     print(f"  - {section}")
        
        return result