import argparse, json
from .protocol import Run, doctor

p = argparse.ArgumentParser()
p.add_argument("command", choices=["doctor", "init"])
p.add_argument("--arm", choices=list("ABC"), default="B")
args = p.parse_args()
print(json.dumps(doctor() if args.command == "doctor" else Run(args.arm).meta, indent=2))
