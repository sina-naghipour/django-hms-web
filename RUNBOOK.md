# Create Virtual Environment

to start working on this project, first create a virtual environment :

```bash
python -m venv .venv-name
```

# Install Required Packages

and then after activating it run the following command:

```bash
pip install -r requirements.txt
```

# Generate Fake Data

### Run command with default values
```bash
python manage.py generate_data
```
### Generate more data with custom parameters
```bash
python manage.py generate_data --hotels 10 --rooms-per-hotel 20 --reservations 50
```
### Clear existing data and generate new data
```bash
python manage.py generate_data --clear
```
### Show help information about the command
```bash
python manage.py generate_data --help
```