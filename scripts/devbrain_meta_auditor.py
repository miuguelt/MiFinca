import os
import sys
import json
from datetime import datetime

class DevBrainMetaAuditor:
    """
    Self-auditing tool for the DevBrain Master Brain.
    Checks for compliance with 'Hardened' standards and hybrid infrastructure health.
    """
    def __init__(self, root_path):
        self.root_path = root_path
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "status": "PASS",
            "findings": [],
            "scores": {
                "security": 100,
                "performance": 100,
                "architecture": 100
            }
        }

    def audit_security(self):
        # 1. Check for hardcoded secrets in docker-compose
        dc_path = os.path.join(self.root_path, "docker-compose.yml")
        if os.path.exists(dc_path):
            with open(dc_path, "r", encoding="utf-8") as f:
                content = f.read()
                sensitive_terms = ["FLASK_SECRET_KEY=", "JWT_SECRET_KEY=", "DB_PASSWORD=", "root_pass"]
                for term in sensitive_terms:
                    if term in content and "${" not in content:
                        self.results["findings"].append(f"CRITICAL: Hardcoded secret found in docker-compose.yml: {term}")
                        self.results["scores"]["security"] -= 25
                        self.results["status"] = "FAIL"

        # 2. Check for .env in gitignore
        gi_path = os.path.join(self.root_path, ".gitignore")
        if os.path.exists(gi_path):
            with open(gi_path, "r", encoding="utf-8") as f:
                content = f.read()
                if ".env" not in content:
                    self.results["findings"].append("WARNING: .env not found in .gitignore")
                    self.results["scores"]["security"] -= 10

    def audit_performance(self):
        # 1. Check for Gunicorn workers
        dc_path = os.path.join(self.root_path, "docker-compose.yml")
        if os.path.exists(dc_path):
            with open(dc_path, "r", encoding="utf-8") as f:
                content = f.read()
                if "--workers 1" in content:
                    self.results["findings"].append("WARNING: Gunicorn running with only 1 worker")
                    self.results["scores"]["performance"] -= 20

    def audit_architecture(self):
        # 1. Flat folder check
        namespaces_path = os.path.join(self.root_path, "BackFinca", "app", "namespaces")
        if os.path.exists(namespaces_path):
            files = [f for f in os.listdir(namespaces_path) if f.endswith(".py")]
            if len(files) > 10:
                self.results["findings"].append(f"ARCHITECTURE: Flat folder detected in namespaces ({len(files)} files). Group by domain suggested.")
                self.results["scores"]["architecture"] -= 15

    def run(self):
        self.audit_security()
        self.audit_performance()
        self.audit_architecture()
        return self.results

if __name__ == "__main__":
    auditor = DevBrainMetaAuditor(".")
    results = auditor.run()
    print(json.dumps(results, indent=2))
