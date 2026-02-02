from pathlib import Path
from src import logger

log = logger.setup.Simple(name='HHCopilot')

ROOT: Path = Path(__file__).parent.parent
