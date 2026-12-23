"""Print the declarations a snapshot recorded, one `kind name` per line."""
import json
import sys

sections = json.load(open(sys.argv[1], encoding="utf-8"))["sections"]
payload = sections["declarations"]["payload"]
for function in payload["functions"]:
    print("function", function["name"])
for name in payload["typedefs"]:
    print("typedef", name)
for record in sections["types"]["payload"]["types"]:
    print("type", record["name"])
