"""Every tunable setting for Crop Coach lives here. Edit this file, not the logic."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUIDE_DIR = ROOT / "data" / "guide"
CHROMA_DIR = ROOT / ".chroma_cropcoach"      # separate from your course .chroma folder
DB_PATH = ROOT / "data" / "cropcoach.sqlite"  # memory: past queries + outcomes
COLLECTION = "crop_guide"

# crop name -> words that identify that crop inside the guide. Add crops here.
CROPS = {
    "wheat": ["wheat", "gehun", "gehu"],
    "rice": ["rice", "paddy", "dhan"],
    "tomato": ["tomato", "tomatoes", "tamatar"],
    "potato": ["potato", "potatoes", "aloo"],
    "onion": ["onion", "onions", "pyaz"],
    "brinjal": ["brinjal", "eggplant", "aubergine", "baingan"],
    "chilli": ["chilli", "chillies", "chili", "mirch", "pepper"],
    "okra": ["okra", "bhindi", "ladyfinger"],
    "mango": ["mango", "mangoes", "aam"],
    "banana": ["banana", "bananas", "kela"],
    "grapes": ["grapes", "grape", "angoor"],
    "citrus": ["citrus", "orange", "lemon", "kinnow", "nimbu"],
}
GENERAL = "general"          # chunks that are not about one specific crop
DEFAULT_PLACE = "Ludhiana"   # pre-filled in the sidebar; change to your demo location

# LLM (Groq). Try "llama-3.3-70b-versatile" for better accuracy if your key allows it.
MODEL = os.environ.get("CROPCOACH_MODEL", "openai/gpt-oss-20b")

# Retrieval
CHUNK_MAX_CHARS = 1000
TOP_K_SEED = 4        # automatic first search
TOP_K_SEARCH = 3      # each extra search the agent asks for
MAX_STEPS = 3         # LLM calls in the agent loop (plus at most 1 repair call)
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "  # BGE query prefix

# Confidence caps from retrieval similarity (cosine). TUNE these on your real guide.
SCORE_LOW = 0.50      # best cited passage below this -> confidence forced to LOW
SCORE_MEDIUM = 0.60   # below this -> HIGH is capped to MEDIUM

# If the farmer's text contains any of these, we always show the escalation box.
SERIOUS_KEYWORDS = [
    "dying", "dead", "wilting", "spreading", "outbreak", "whole field", "entire field",
    "poison", "flood", "hail", "locust", "drought", "burnt", "rotting", "swarm", "epidemic",
]

# Shown to the farmer. VERIFY the helpline number before the demo.
ESCALATION_TEXT = (
    "This may be serious. Please contact your local agriculture extension officer or "
    "Krishi Vigyan Kendra (KVK) before acting. Kisan Call Centre (India, toll-free): "
    "1800-180-1551."
)
FOOTER_TEXT = (
    "Advice comes only from the guide and the forecast shown. For a serious or spreading "
    "problem, contact your extension officer."
)
