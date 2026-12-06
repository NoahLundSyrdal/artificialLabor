import os
import random
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# Set random seed for reproducibility
random.seed(42)

# Create inputs directory if it doesn't exist
os.makedirs('./inputs', exist_ok=True)

# Generate synthetic hiring tracker data
def generate_hiring_tracker():
    # Define possible values for each column
    candidate_names = ['John Doe', 'Jane Smith', 'Alice Johnson', 'Bob Brown', 'Charlie Davis', 'Diana Evans', 'Ethan Green', 'Fiona Harris', 'George Clark', 'Hannah Lewis']
    roles = ['Software Engineer', 'Data Scientist', 'Product Manager', 'UX Designer', 'Marketing Specialist', 'Sales Representative', 'HR Coordinator', 'Finance Analyst', 'Operations Manager', 'Customer Support']
    stages = ['Application Received', 'Phone Screen', 'Technical Interview', 'Manager Interview', 'Offer Extended', 'Offer Accepted', 'Hired', 'Rejected']
    sources = ['LinkedIn', 'Indeed', 'Company Website', 'Referral', 'Job Fair', 'Employee Referral', 'Other']
    date_format = '%Y-%m-%d'

    # Generate random dates within the last year
    start_date = datetime.now() - timedelta(days=365)
    end_date = datetime.now()

    # Generate data for each row
    data = []
    for _ in range(47):
        candidate_name = random.choice(candidate_names)
        role = random.choice(roles)
        stage = random.choice(stages)
        source = random.choice(sources)
        application_date = start_date + timedelta(days=random.randint(0, 365))
        last_updated = application_date + timedelta(days=random.randint(0, 30))

        # Introduce some inconsistencies and messiness
        if random.random() < 0.1:
            candidate_name = candidate_name.lower()
        if random.random() < 0.1:
            role = role.upper()
        if random.random() < 0.1:
            stage = stage.replace(' ', '_')
        if random.random() < 0.1:
            source = source + str(random.randint(1, 10))
        if random.random() < 0.1:
            application_date = application_date.strftime('%m/%d/%Y')
        else:
            application_date = application_date.strftime(date_format)
        if random.random() < 0.1:
            last_updated = last_updated.strftime('%d-%m-%Y')
        else:
            last_updated = last_updated.strftime(date_format)

        data.append([candidate_name, role, stage, source, application_date, last_updated])

    # Create DataFrame
    df = pd.DataFrame(data, columns=['Candidate Name', 'Role', 'Stage', 'Source', 'Application Date', 'Last Updated'])

    # Introduce duplicates and missing values
    if random.random() < 0.3:
        df = pd.concat([df, df.iloc[random.sample(range(len(df)), min(3, len(df)))]], ignore_index=True)
    if random.random() < 0.3:
        rows = random.sample(range(len(df)), min(5, len(df)))
        cols = random.sample(df.columns.tolist(), min(2, len(df.columns)))
        for row in rows:
            for col in cols:
                df.at[row, col] = np.nan

    return df

# Save the synthetic hiring tracker to an Excel file
def save_hiring_tracker(df, filename):
    filepath = os.path.join('./inputs', filename)
    df.to_excel(filepath, index=False, engine='openpyxl')
    print(f"Generated synthetic hiring tracker: {filepath}")

# Generate and save the synthetic hiring tracker
hiring_tracker = generate_hiring_tracker()
save_hiring_tracker(hiring_tracker, 'hiring_tracker.xlsx')
