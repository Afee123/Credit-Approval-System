import pandas as pd
from .models import Customer, Loan

def normalize_columns(df):
    """Make all column names lowercase and replace spaces/special chars."""
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df

def ingest_data(customer_file='customer_data.xlsx', loan_file='loan_data.xlsx'):
    """
    Reads customer and loan Excel files and loads them into the database.
    Works with your provided Excel headers.
    """
    try:
        # --- Load and normalize customer data ---
        customers = pd.read_excel(customer_file)
        customers = normalize_columns(customers)
        # Now columns are:
        # ['customer_id', 'first_name', 'last_name', 'age', 'phone_number', 'monthly_salary', 'approved_limit']

        for _, row in customers.iterrows():
            Customer.objects.get_or_create(
                customer_id=row['customer_id'],
                first_name=row['first_name'],
                last_name=row['last_name'],
                age=row['age'],
                phone_number=row['phone_number'],
                monthly_income=row['monthly_salary'],
                approved_limit=row['approved_limit'],
                current_debt=0  # default since not in Excel
            )

        # --- Load and normalize loan data ---
        loans = pd.read_excel(loan_file)
        loans = normalize_columns(loans)
        # Example expected columns:
        # ['customer_id', 'loan_id', 'loan_amount', 'tenure', 'interest_rate', 'monthly_repayment_(emi)',
        #  'emis_paid_on_time', 'start_date', 'end_date']

        for _, row in loans.iterrows():
            cust = Customer.objects.filter(customer_id=row['customer_id']).first()
            if cust:
                Loan.objects.update_or_create(   # ✅ replaces get_or_create
                    loan_id=row['loan_id'],
                    defaults={
                        'customer': cust,
                        'loan_amount': row['loan_amount'],
                        'tenure': row['tenure'],
                        'interest_rate': row['interest_rate'],
                        'monthly_installment': row['monthly_payment'],
                        'emis_paid_on_time': row['emis_paid_on_time'],
                        'start_date': row['date_of_approval'],
                        'end_date': row['end_date']
                    }
                )


        print("✅ Data ingestion complete.")

    except Exception as e:
        print(f"⚠️ Data ingestion failed: {e}")





