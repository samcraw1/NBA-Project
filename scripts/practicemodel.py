weather = [(30, 0), (45, 0), (50, 0), (70, 1), (80, 1), (90, 1)]

dial = 0

for _ in range(100):
    for temp, answer in weather:

        if temp > dial:
            guess = 1
        else:
            guess = 0

        if guess > answer:
            dial += 1
        elif guess < answer:
            dial -= 1

print(dial)



if 30 is greater than dial 
    guess = 1
else: 
    guess = 0


if 1 > 0
    dial += 1
elif guess < answer:
    dial -= 1


then loop thru again with 45?


    ff