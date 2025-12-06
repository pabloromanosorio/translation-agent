import os
import json
import hashlib
from typing import List, Dict, Any
from docx import Document
from pypdf import PdfReader

class Harvester:
    def __init__(self, project_root: str):
        self.project_root = project_root
        self.input_source = os.path.join(project_root, "input", "source")
        self.input_refs = os.path.join(project_root, "input", "references")
        self.memory_path = os.path.join(project_root, "project_memory")
        self.state_file = os.path.join(self.memory_path, "project_state.json")

    def scan_files(self) -> Dict[str, List[str]]:
        """Scans input directories for available files."""
        source_files = [f for f in os.listdir(self.input_source) if f.endswith(('.docx', '.txt')) and not f.startswith('~$')]
        ref_files = [f for f in os.listdir(self.input_refs) if f.endswith(('.docx', '.pdf', '.txt')) and not f.startswith('~$')]
        return {"source": source_files, "references": ref_files}

    def extract_text_from_docx(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Extracts text and basic style info from DOCX.
        Returns a list of segments (paragraphs).
        """
        doc = Document(file_path)
        segments = []
        para_id = 0

        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue

            # Basic style capture (Headings, Normal)
            style_name = para.style.name

            segments.append({
                "id": para_id,
                "source_text": text,
                "style": style_name,
                "target_text": "", # Placeholder
                "status": "pending"
            })
            para_id += 1

        return segments

    def extract_text_from_txt(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Extracts text from TXT file.
        Returns a list of segments (paragraphs).
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Split content into paragraphs/segments
        paragraphs = content.split('\n\n')
        segments = []
        para_id = 0

        for para in paragraphs:
            text = para.strip()
            if not text:
                continue

            segments.append({
                "id": para_id,
                "source_text": text,
                "style": "Normal",  # Default style for txt files
                "target_text": "", # Placeholder
                "status": "pending"
            })
            para_id += 1

        return segments

    def extract_text_from_pdf(self, file_path: str) -> str:
        """Reads text from PDF for reference material."""
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text

    def initialize_project(self):
        """Main entry point to harvest data and create project_state.json"""
        files = self.scan_files()

        if not files["source"]:
            print("No source files found in input/source/")
            return

        # Primary Source Processing (Taking the first one for now)
        main_source = files["source"][0]
        source_path = os.path.join(self.input_source, main_source)
        print(f"Processing Source: {main_source}")

        if main_source.endswith('.docx'):
            segments = self.extract_text_from_docx(source_path)
        elif main_source.endswith('.txt'):
            segments = self.extract_text_from_txt(source_path)
        else:
            print(f"Unsupported file type for {main_source}")
            return

        # Reference Processing
        refs_content = []
        for ref_file in files["references"]:
            ref_path = os.path.join(self.input_refs, ref_file)
            print(f"Processing Reference: {ref_file}")
            if ref_file.endswith('.pdf'):
                content = self.extract_text_from_pdf(ref_path)
            elif ref_file.endswith('.docx'):
                 # Simplified docx read for refs
                 doc = Document(ref_path)
                 content = "\n".join([p.text for p in doc.paragraphs])
            else:
                content = ""

            refs_content.append({
                "filename": ref_file,
                "content_snippet": content[:2000] # Store snippet, maybe save full elsewhere
            })

        # Construct State
        state = {
            "meta": {
                "source_file": main_source,
                "source_hash": hashlib.md5(open(source_path, 'rb').read()).hexdigest(),
                "target_lang": "es-CO", # Defaulting for now
                "status": "phase_0_complete"
            },
            "segments": segments,
            "references": refs_content,
            "glossary": [],
            "style_rules": []
        }

        # Save State
        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(state, f, indent=2, ensure_ascii=False)

        print(f"Project initialized. State saved to {self.state_file}")
        print(f"Extracted {len(segments)} segments.")

if __name__ == "__main__":
    h = Harvester(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    h.initialize_project()