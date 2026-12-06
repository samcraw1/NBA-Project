import os



file_path = "/Users/sam/Desktop/test.txt"

count = 1

while os.path.exists(file_path):
    file_path = f"/Users/sam/Desktop/test_copy_{count}.txt"
    count += 1

with open(file_path, "w") as file:
    file.write("hi")