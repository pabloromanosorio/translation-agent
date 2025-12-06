import os
import json
from openai import OpenAI
from rich.console import Console
from rich.markdown import Markdown
from rich.prompt import Prompt
from dotenv import load_dotenv

from src.harvester import Harvester
from src.analyst import Analyst
from src.translator import Translator
from src.editor import Editor

load_dotenv()
console = Console()

class Session:
    def __init__(self, project_root):
        self.project_root = project_root
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            console.print("[bold red]WARNING: OPENROUTER_API_KEY not found in .env[/bold red]")
        
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
            default_headers={"HTTP-Referer": "https://github.com/translation-agent"}
        )
        self.model_name = os.getenv("OPENROUTER_MODEL", "google/gemini-pro-1.5")
        
        self.tools = {
            "harvest": Harvester(project_root),
            "analyze": Analyst(project_root),
            "translate": Translator(project_root),
            "critique": Editor(project_root)
        }
        self.history = []

    def get_project_status(self):
        state_path = os.path.join(self.project_root, "project_memory", "project_state.json")
        if not os.path.exists(state_path):
            return "Project not initialized (No state file)."
        with open(state_path, 'r') as f:
            state = json.load(f)
        n_segs = len(state.get('segments', []))
        n_trans = sum(1 for s in state.get('segments', []) if s.get('status') in ['translated', 'reviewed'])
        return f"Project has {n_segs} segments. {n_trans} translated. Status: {state.get('meta', {}).get('status', 'Unknown')}"

    def determine_action(self, user_input):
        status_str = self.get_project_status()
        system_prompt = f"""
        You are the Orchestrator for a Translation Agent.
        PROJECT STATUS: {status_str}
        AVAILABLE TOOLS:
        1. 'harvest': Scans source DOCX, initializes project.
        2. 'analyze': Extracts glossary/rules.
        3. 'translate': Runs draft translation.
        4. 'critique': Runs editor review.
        5. 'chat': Reply to user.
        
        USER INPUT: "{user_input}"
        
        OUTPUT JSON:
        {{ "tool": "tool_name", "reply": "Explanation..." }}
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": "Decide."}
                ],
                response_format={"type": "json_object"}
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return {"tool": "chat", "reply": f"Error: {e}"}

    def start_loop(self):
        console.print("[bold green]Translation Agent (OpenRouter Edition) Initialized.[/bold green]")
        console.print(f"[dim]{self.get_project_status()}[/dim]")
        console.print("How can I help you? (Type 'exit' to quit)")

        while True:
            user_input = Prompt.ask("\n[bold cyan]You[/bold cyan]")
            if user_input.lower() in ['exit', 'quit']:
                break
            
            decision = self.determine_action(user_input)
            tool_name = decision.get('tool')
            reply = decision.get('reply')
            
            console.print(f"[bold green]Agent[/bold green]: {reply}")
            
            if tool_name != 'chat' and tool_name in self.tools:
                try:
                    if tool_name == 'harvest': self.tools['harvest'].initialize_project()
                    elif tool_name == 'analyze': self.tools['analyze'].generate_constitution()
                    elif tool_name == 'translate': self.tools['translate'].run_translation()
                    elif tool_name == 'critique': self.tools['critique'].run_critique()
                    console.print(f"[dim]Tool '{tool_name}' execution complete.[/dim]")
                except Exception as e:
                    console.print(f"[bold red]Error executing {tool_name}: {e}[/bold red]")