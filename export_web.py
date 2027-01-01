"""Rebuild standalone browser app using the exported model."""
import json
from pathlib import Path
here=Path(__file__).parent
model=json.loads((here/'model.json').read_text())
(here/'index.html').write_text((here/'index.template').read_text().replace('__MODEL__',json.dumps(model,separators=(',',':'))))
