import random


def main() -> None:
    print("Игра 'Угадай число'")
    print("Я загадал число от 1 до 100.")

    secret_number = random.randint(1, 100)
    attempts = 0

    while True:
        user_input = input("Введи число: ").strip()

        if not user_input.isdigit():
            print("Пожалуйста, введи целое положительное число.")
            continue

        guess = int(user_input)

        if guess < 1 or guess > 100:
            print("Число должно быть в диапазоне от 1 до 100.")
            continue

        attempts += 1

        if guess < secret_number:
            print("Слишком маленькое!")
        elif guess > secret_number:
            print("Слишком большое!")
        else:
            print(f"Поздравляю! Ты угадал число за {attempts} попыток.")
            break


if __name__ == "__main__":
    main()
