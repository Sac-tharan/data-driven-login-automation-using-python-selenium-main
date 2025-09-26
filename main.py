import csv
import time
import pytest
import logging
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By

# Setup logging configuration
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

# Constants
CSV_FILE = 'login_data.csv'
test_results = {}  # Dictionary to store results: row_index -> result


# Function to initialize the Selenium WebDriver
def init_driver():
    options = Options()
    options.headless = False  # Set to True if you want to run headless
    driver_path = ChromeDriverManager().install()
    service = Service(driver_path)
    driver = webdriver.Chrome(service=service, options=options)
    return driver


# Function to get element by locator type and value
def get_element(driver, locator_type, locator_value):
    """Return the element based on the locator type and value."""
    if locator_type == "id":
        return driver.find_element(By.ID, locator_value)
    elif locator_type == "name":
        return driver.find_element(By.NAME, locator_value)
    elif locator_type == "xpath":
        return driver.find_element(By.XPATH, locator_value)
    elif locator_type == "class":
        return driver.find_element(By.CLASS_NAME, locator_value)
    elif locator_type == "css":
        return driver.find_element(By.CSS_SELECTOR, locator_value)
    else:
        raise ValueError(f"Unsupported locator type: {locator_type}")


# Function to read the CSV file and yield login data
def read_csv_and_login(csv_file):
    with open(csv_file, 'r') as csvfile:
        csv_reader = list(csv.reader(csvfile))
        for index, row in enumerate(csv_reader[1:], start=1):  # start=1 to skip header
            yield index, row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9]


# Function to write the result to the CSV file
def write_result_to_csv(row_index, actual_result):
    """Update the CSV with the actual test result."""
    rows = []

    # Read the CSV file
    with open(CSV_FILE, mode='r', newline='') as file:
        csv_reader = csv.reader(file)
        rows = list(csv_reader)

    # Update the actual_result for the respective row
    rows[row_index][10] = actual_result  # Column 10 is 'actual_result' (0-indexed)

    # Write back to the CSV file
    with open(CSV_FILE, mode='w', newline='') as file:
        csv_writer = csv.writer(file)
        csv_writer.writerows(rows)


# Define the pytest fixture to set up and tear down the WebDriver
@pytest.fixture(scope="session")
def driver():
    """Fixture to initialize the WebDriver once for the entire session."""
    driver = init_driver()  # Initialize the driver
    yield driver  # Yield driver to the test function
    driver.quit()  # Quit the driver after all tests are done


@pytest.mark.parametrize("row_index, url, username_locator_type, username_locator_value, password_locator_type,"
                         " password_locator_value, submit_button_locator_type, submit_button_locator_value,"
                         " username_value, password_value, expected_result",
                         read_csv_and_login(CSV_FILE))
def test_login(driver, row_index, url, username_locator_type, username_locator_value, password_locator_type,
               password_locator_value, submit_button_locator_type, submit_button_locator_value,
               username_value, password_value, expected_result):
    """Test the login functionality based on CSV data."""
    actual_result = None

    # Check if username or password is empty and mark as failed if true
    if not username_value or not password_value:
        actual_result = "login not successful"
        write_result_to_csv(row_index, actual_result)
        logging.error(f"Row {row_index}: Username or password is missing.")
        return

    try:
        logging.info(f"Opening URL: {url}")
        driver.get(url)

        # Enter the username and password, then submit
        get_element(driver, username_locator_type, username_locator_value).send_keys(username_value)
        get_element(driver, password_locator_type, password_locator_value).send_keys(password_value)
        get_element(driver, submit_button_locator_type, submit_button_locator_value).click()

        time.sleep(2)  # Wait for page to load or redirection

        # If no error occurs, assume login was successful
        actual_result = "login successful"

    except Exception as e:
        # If an error occurs during the login process (like an element not found), mark as failed
        logging.error(f"Error during login: {e}")
        actual_result = "login not successful"

    finally:
        # Write the result to CSV
        write_result_to_csv(row_index, actual_result)
        logging.info(f"Test result for row {row_index}: {actual_result}")

    # Assert that the actual result matches the expected result
    assert actual_result == expected_result, f"Row {row_index}: Expected '{expected_result}', but got '{actual_result}'"
