from flask_mail import Message
from flask import current_app
from toll.extensions import mail

POLICE_EMAIL = "akv@acharya.ac.in"

def send_toll_deduction_email(vehicle, amount):
    print("[EMAIL] Attempting to send toll deduction email to:", vehicle.email)
    with current_app.app_context():
        msg = Message(
            subject="Toll Fee Deducted",
            recipients=[vehicle.email],
            body=f"""
    Dear {vehicle.owner_name},

    ₹{amount} has been deducted from your toll card.

    Vehicle Number: {vehicle.vehicle_number}
    Vehicle Type: {vehicle.vehicle_type}

    Thank you,
    ANPR Toll Booth System
    """
        )
        mail.send(msg)
        print("[EMAIL] Toll deduction email SENT successfully")



def send_stolen_vehicle_alert(vehicle):
    with current_app.app_context():
        subject = "🚨 STOLEN VEHICLE DETECTED"
        body = f"""
    ALERT!

    Stolen vehicle detected at toll booth.

    Vehicle Number: {vehicle.vehicle_number}
    Owner: {vehicle.owner_name}
    Registered Email: {vehicle.email}

    Immediate action required.
    """

        # Send to owner
        mail.send(Message(
            subject=subject,
            recipients=[vehicle.email],
            body=body
        ))

        # Send to police
        mail.send(Message(
            subject=subject,
            recipients=[POLICE_EMAIL],
            body=body
        ))
