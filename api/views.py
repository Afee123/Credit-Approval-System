from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import Customer, Loan
from .serializers import CustomerSerializer, LoanSerializer
import math

# Helper for EMI calculation
def calculate_emi(principal, rate, tenure):
    r = rate / (12 * 100)
    emi = (principal * r * (1 + r)**tenure) / ((1 + r)**tenure - 1)
    return round(emi, 2)

# /register
@api_view(['POST'])
def register(request):
    data = request.data
    approved_limit = round(36 * float(data['monthly_income']), -5)
    customer = Customer.objects.create(
        first_name=data['first_name'],
        last_name=data['last_name'],
        age=data['age'],
        monthly_income=data['monthly_income'],
        phone_number=data['phone_number'],
        approved_limit=approved_limit
    )
    serializer = CustomerSerializer(customer)
    return Response(serializer.data, status=status.HTTP_201_CREATED)

# /check-eligibility
@api_view(['POST'])
def check_eligibility(request):
    try:
        cust = Customer.objects.get(customer_id=request.data['customer_id'])
    except Customer.DoesNotExist:
        return Response({'error': 'Customer not found'}, status=404)

    loan_amount = float(request.data['loan_amount'])
    rate = float(request.data['interest_rate'])
    tenure = int(request.data['tenure'])

    # credit scoring
    loans = Loan.objects.filter(customer=cust)
    score = 100
    if sum(l.loan_amount for l in loans) > cust.approved_limit:
        score = 0
    else:
        score -= len(loans) * 5
        score -= sum(l.loan_amount for l in loans) / cust.approved_limit * 10

    if score > 50:
        corrected_rate = rate
    elif 30 < score <= 50:
        corrected_rate = max(rate, 12)
    elif 10 < score <= 30:
        corrected_rate = max(rate, 16)
    else:
        return Response({'approval': False, 'message': 'Low credit score'}, status=200)

    emi = calculate_emi(loan_amount, corrected_rate, tenure)
    return Response({
        'customer_id': cust.customer_id,
        'approval': True,
        'interest_rate': rate,
        'corrected_interest_rate': corrected_rate,
        'tenure': tenure,
        'monthly_installment': emi
    }, status=200)

@api_view(['POST'])
def create_loan(request):
    data = request.data
    try:
        cust = Customer.objects.get(customer_id=data['customer_id'])
    except Customer.DoesNotExist:
        return Response({'error': 'Customer not found'}, status=status.HTTP_404_NOT_FOUND)

    loan_amount = float(data['loan_amount'])
    rate = float(data['interest_rate'])
    tenure = int(data['tenure'])

    # --- Inline eligibility logic ---
    loans = Loan.objects.filter(customer=cust)
    score = 100
    if sum(l.loan_amount for l in loans) > cust.approved_limit:
        score = 0
    else:
        score -= len(loans) * 5
        score -= sum(l.loan_amount for l in loans) / cust.approved_limit * 10

    if score > 50:
        corrected_rate = rate
    elif 30 < score <= 50:
        corrected_rate = max(rate, 12)
    elif 10 < score <= 30:
        corrected_rate = max(rate, 16)
    else:
        return Response({
            'loan_approved': False,
            'message': 'Low credit score, loan not approved'
        }, status=200)

    emi = calculate_emi(loan_amount, corrected_rate, tenure)

    # --- Check salary rule ---
    existing_emis = sum(l.monthly_installment for l in loans)
    if existing_emis + emi > 0.5 * cust.monthly_income:
        return Response({
            'loan_approved': False,
            'message': 'Total EMIs exceed 50% of monthly income'
        }, status=200)

    # --- Create new loan ---
    loan = Loan.objects.create(
        customer=cust,
        loan_amount=loan_amount,
        interest_rate=corrected_rate,
        tenure=tenure,
        monthly_installment=emi
    )

    return Response({
        'loan_id': loan.loan_id,
        'loan_approved': True,
        'message': 'Loan approved successfully',
        'monthly_installment': emi
    }, status=201)


# /view-loan/<loan_id>
@api_view(['GET'])
def view_loan(request, loan_id):
    try:
        loan = Loan.objects.get(loan_id=loan_id)
    except Loan.DoesNotExist:
        return Response({'error': 'Loan not found'}, status=404)
    serializer = LoanSerializer(loan)
    return Response(serializer.data)

# /view-loans/<customer_id>
@api_view(['GET'])
def view_loans(request, customer_id):
    loans = Loan.objects.filter(customer__customer_id=customer_id)
    data = [{
        'loan_id': l.loan_id,
        'loan_amount': l.loan_amount,
        'interest_rate': l.interest_rate,
        'monthly_installment': l.monthly_installment,
        'repayments_left': l.tenure - l.emis_paid_on_time
    } for l in loans]
    return Response(data)
