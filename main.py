from window import PetWindow
from pet    import Pet


def main():
    app = PetWindow()
    Pet(app, app.canvas)
    app.mainloop()


if __name__ == "__main__":
    main()
