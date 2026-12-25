
import hashlib
import time

data = b"green-devops-test"

start = time.monotonic()

while time.monotonic() - start < 30:
    data = hashlib.sha256(data).digest()

print("30-second CPU workload completed.")
