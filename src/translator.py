import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class Translator:
    def __init__(self, project_root: str):
        self.project_root = project_root
        self.memory_path = os.path.join(project_root, "project_memory")
        self.state_file = os.path.join(self.memory_path, "project_state.json")
        self.prompt_file = os.path.join(project_root, "prompts", "translator_prompt.txt")
        
        api_key = os.getenv("OPENROUTER_API_KEY")
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
            default_headers={"HTTP-Referer": "https://github.com/translation-agent"}
        )
        self.model_name = os.getenv("OPENROUTER_MODEL", "google/gemini-pro-1.5")

    def load_state(self):
        with open(self.state_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def sync_markdown_to_state(self, state):
        glossary_path = os.path.join(self.memory_path, "glossary.md")
        if os.path.exists(glossary_path):
            with open(glossary_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            new_glossary = []
            for line in lines:
                if line.startswith('|') and not line.startswith('| Term') and not line.startswith('| :---'):
                    parts = [p.strip() for p in line.split('|')]
                    if len(parts) >= 3:
                        new_glossary.append({
                            "term": parts[1], 
                            "translation": parts[2], 
                            "notes": parts[3] if len(parts) > 3 else ""
                        })
            state['glossary'] = new_glossary
            print(f"Synced {len(new_glossary)} terms from glossary.md")
        return state

    def run_translation(self):
        print("Translator Agent starting...")
        state = self.load_state()
        state = self.sync_markdown_to_state(state)
        
        glossary_str = "\n".join([f"{t['term']} -> {t['translation']}" for t in state['glossary']])
        rules_str = "\n".join([f"{r['category']}: {r['rule']}" for r in state['style_rules']])
        
        with open(self.prompt_file, 'r') as f:
            template = f.read()

        prev_context = "Start of document."
        
        for i, seg in enumerate(state['segments']):
            if seg.get('status') == 'translated':
                continue 
            
            print(f"Translating segment {seg['id']}...")
            
            final_prompt = template.replace("{glossary}", glossary_str)\
                                   .replace("{rules}", rules_str)\
                                   .replace("{project_summary}", "Legal Document")\
                                   .replace("{prev_context}", prev_context)\
                                   .replace("{source_chunk}", seg['source_text'])

            try:
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": "You are a professional translator. Output only valid JSON with no additional text, comments, or markdown formatting."},
                        {"role": "user", "content": final_prompt}
                    ],
                    response_format={"type": "json_object"}
                )
                
                result = json.loads(response.choices[0].message.content)
                
                seg['target_text'] = result.get('translation', '')
                seg['status'] = 'translated'
                prev_context = seg['target_text'][-200:]
                
            except Exception as e:
                print(f"Error translating segment {seg['id']}: {e}")
                seg['status'] = 'error'

        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(state, f, indent=2, ensure_ascii=False)

        self.create_worktable_view(state)
        print("Translation complete. Check project_memory/worktable.md")

    def create_worktable_view(self, state):
        with open(os.path.join(self.memory_path, "worktable.md"), 'w', encoding='utf-8') as f:
            f.write("# Translation Worktable\n\n")
            f.write("| ID | Source (English) | Target (Spanish) | Status |\n")
            f.write("| :--- | :--- | :--- | :--- |\n")
            for seg in state['segments']:
                src = seg['source_text'].replace('|', '\\|').replace('\n', '<br>')
                tgt = seg['target_text'].replace('|', '\\|').replace('\n', '<br>')
                f.write(f"| {seg['id']} | {src} | {tgt} | {seg['status']} |\n")