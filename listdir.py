import os 



files = os.listdir("/Users/sam/Desktop")

under = []
over = []
total_size = 0



for file in files:
    file_path = os.path.join("/Users/sam/Desktop", file)

    if os.path.isfile(file_path):
        file_size = os.path.getsize(file_path)
        total_size += file_size
        
        biggest_file_size = 0
        



        if file_size > 100 * 1024 * 1024:
            over.append(file)
        
        elif file_size < 100 * 1024 * 1024:
            under.append(file)

        if(file_size > biggest_file_size):
            biggest_file_size = file_size
            biggest_file = file


print(f"files 100 mb or smaller: {len(under)}")
print(f"files 100mb or bigger: {len(over)}")
print(f"largest file: {biggest_file}")
print(f"size: {biggest_file_size / 1024**2:.2f}")
print(f"desktop size: {total_size /1024**3:.2f} GB")
##print(f"desktop size:{sum(over)}")

        



    
