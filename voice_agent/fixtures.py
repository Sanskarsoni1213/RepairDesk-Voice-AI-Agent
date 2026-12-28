from .models import CallInput, Visit


def mock_visits():
    rows = [
        ("V01","C01","Aanya","T1","09:00","Refrigerator"),
        ("V02","C02","Kabir","T2","09:00","Washing machine"),
        ("V03","C03","Meera","T3","09:00","AC"),
        ("V04","C04","Rohan","T1","11:00","Microwave"),
        ("V05","C05","Nisha","T1","14:00","Washing machine"),
        ("V06","C06","Dev","T2","11:00","AC"),
        ("V07","C07","Isha","T3","11:00","Refrigerator"),
        ("V08","C08","Arjun","T2","14:00","Microwave"),
        ("V09","C09","Kavya","T3","14:00","AC"),
        ("V10","C10","Anil","T1","16:00","Refrigerator"),
    ]
    return [Visit(**dict(zip(("visit_id","customer_id","customer_name","technician_id","slot","appliance"), row))) for row in rows]


def mock_waiting_list():
    return [
        {"customer_id":"W01","customer_name":"Vani","appliance":"AC","slot":"09:00"},
        {"customer_id":"W02","customer_name":"Neel","appliance":"Refrigerator","slot":"16:00"},
        {"customer_id":"W03","customer_name":"Tara","appliance":"Washing machine","slot":"11:00"},
        {"customer_id":"W04","customer_name":"Om","appliance":"Microwave","slot":"14:00"},
    ]


def mock_calls():
    return {
       "V01": CallInput(choice="7", case=1),
       "V02": CallInput(choice=None, case=2),
       "V03": CallInput(choice="1", response="Actually, I will not be home", case=3),
       "V04": CallInput(choice="3", response="Microwave not heating; near City Park; Come sometime after lunch, maybe", case=4),
       "V05": CallInput(choice="3", response="Washing machine leaking; near Green Tower; 11 AM", case=5),
       "V06": CallInput(choice="1", response="AC has a burning smell; near Metro Gate; 11 AM", case=6),
       "V07": CallInput(choice="1", response="Fridge not cooling; near School Gate; 11 AM. How much will the repair cost?", case=7),
       "V08": CallInput(choice="1", response="Do not call me again", case=8),
       "V09": CallInput(choice="1", response="AC ठंडा नहीं कर रहा; landmark: मंदिर के पास; 2 PM"),
       "V10": CallInput(choice="2"),
    }
