from app.security.auth import get_current_team

print("HR:", get_current_team("hr-secret-key-change-this"))
print("Finance:", get_current_team("finance-secret-key-change-this"))
print("General:", get_current_team("general-secret-key-change-this"))

try:
    get_current_team("wrong-key")
except Exception as error:
    print("Invalid key:", error.status_code)