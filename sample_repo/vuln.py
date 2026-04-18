def unsafe_function():
    print("Welcome")
    eval("print('This is vulnerable injection')")
