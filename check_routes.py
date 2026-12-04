
from backend import create_app

app = create_app()

print("\nREGISTERED FLASK ROUTES\n")

for rule in app.url_map.iter_rules():
    print(
        rule.endpoint,
        "->",
        rule.rule,
        "| METHODS:",
        rule.methods
    )
