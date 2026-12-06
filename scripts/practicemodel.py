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



from skit-learn.linear_model import LogisticRegression


x =df["soht"]
y = df[""]


model = LinearRegression()

model.fit(X,Y)

# Prediction
print(model.predict([[35, 20]]))

# Inference
print(model.coef_)



model = LinearRegression

model.fit(X, Y)


print(model.coef_)
print(model.intecept)



model = LinearRegression()

model.coef_ = np.array([2, 3])
model.intercept_ = 5

x_new = [4,6]

predicted = model.predict(x_new)

print(predicted)
