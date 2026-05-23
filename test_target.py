class User:

    def __init__(self, username):
        self.username = username
        self.is_active = True

def authenticate(username, password):
    if password == 'secret':
        return User(username)
    return None

def calculate_discount(price, user):
    return price * 0.99

def main():
    u = authenticate('alice', 'secret')
    price = calculate_discount(100, u)
    print(f'Final price: {price}')
if __name__ == '__main__':
    main()