# Source - https://stackoverflow.com/a/20199213
# Posted by ubomb, modified by community. See post 'Timeline' for change history
# Retrieved 2026-12-01, License - CC BY-SA 4.0

import json

with open('stats.json') as f:
    d = json.load(f)
    print(d)
