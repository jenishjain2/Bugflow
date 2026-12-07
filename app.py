import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"==================================================")
    print(f"  BugFlow - Software Issue Tracking & Resolution   ")
    print(f"  Milestone 1: Issue Tracking Foundation (Python) ")
    print(f"  Running on http://localhost:{port}             ")
    print(f"==================================================")
    app.run(host="0.0.0.0", port=port, debug=True)
