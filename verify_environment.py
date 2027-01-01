import sys
import platform

print("Conflict Lab - Environment Verification")
print("---------------------------------------")
print("Python version:", platform.python_version())
print("Python interpreter:", sys.executable)
print("Operating system:", platform.system())
print("Architecture:", platform.machine())
print("Environment is working successfully!")