import typer
import os
from src.harvester import Harvester
from src.analyst import Analyst
from src.translator import Translator
from src.editor import Editor
from src.session import Session

app = typer.Typer()
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

@app.command()
def chat():
    """Starts the Interactive Agent Session (Recommended)"""
    s = Session(PROJECT_ROOT)
    s.start_loop()

@app.command()
def harvest():
    """Scans inputs and initializes project_state.json"""
    h = Harvester(PROJECT_ROOT)
    h.initialize_project()

@app.command()
def analyze():
    """Phase 0: Extracts Glossary & Rules using LLM"""
    a = Analyst(PROJECT_ROOT)
    a.generate_constitution()

@app.command()
def translate():
    """Phase 1: Generates Draft Translation"""
    t = Translator(PROJECT_ROOT)
    t.run_translation()

@app.command()
def critique():
    """Phase 2: Editor Agent reviews and improves draft"""
    e = Editor(PROJECT_ROOT)
    e.run_critique()

if __name__ == "__main__":
    app()