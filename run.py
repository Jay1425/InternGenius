from app import create_app

app = create_app()

if __name__ == "__main__":
	app.run(host="0.0.0.0", port=5000)
# Entry point for development server will be added
