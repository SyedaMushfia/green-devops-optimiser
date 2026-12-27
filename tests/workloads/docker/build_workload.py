
import hashlib
import time

data = b"green-devops-docker-build"
start = time.monotonic()

while time.monotonic() - start < 20:
    data = hashlib.sha256(data).digest()

print("Docker build workload completed.")
