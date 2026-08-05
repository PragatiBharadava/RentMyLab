import os
import django
import random
from datetime import datetime, timedelta, date, time

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rentmylab.settings')
django.setup()

from core.models import College, Department, User, Laboratory, Equipment, Booking, Feedback, Maintenance, Notification
from django.contrib.auth.hashers import make_password

COLLEGES_DATA = [
    {'name': 'LJ University', 'code': 'LJ', 'city': 'Ahmedabad', 'email': 'info@ljku.edu.in'},
    {'name': 'SAL Institute of Technology', 'code': 'SAL', 'city': 'Ahmedabad', 'email': 'info@sal.edu.in'},
    {'name': 'Silver Oak University', 'code': 'SILV', 'city': 'Ahmedabad', 'email': 'contact@silveroakuni.ac.in'},
    {'name': 'GLS University', 'code': 'GLS', 'city': 'Ahmedabad', 'email': 'info@glsuniversity.ac.in'},
    {'name': 'LD College of Engineering', 'code': 'LDC', 'city': 'Ahmedabad', 'email': 'principal@ldce.ac.in'},
    {'name': 'Nirma University', 'code': 'NIRMA', 'city': 'Ahmedabad', 'email': 'info@nirmauni.ac.in'},
]

DEPARTMENTS = ['IT', 'Computer Science', 'EC', 'Mechanical', 'Civil', 'Electrical', 'BioTech', 'Chemical']

# Department Specific Realistic Images
DEPT_IMAGES = {
    'IT': [
        'https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&fit=crop&w=800&q=80',
        'https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=800&q=80',
    ],
    'Computer Science': [
        'https://images.unsplash.com/photo-1517694712202-14dd9538aa97?auto=format&fit=crop&w=800&q=80',
        'https://images.unsplash.com/photo-1531403009284-440f080d1e12?auto=format&fit=crop&w=800&q=80',
    ],
    'EC': [
        'https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=800&q=80',
        'https://images.unsplash.com/photo-1608564697071-ddf911d81370?auto=format&fit=crop&w=800&q=80',
    ],
    'Mechanical': [
        'https://images.unsplash.com/photo-1581091226825-a6a2a5aee158?auto=format&fit=crop&w=800&q=80',
        'https://images.unsplash.com/photo-1563986768609-322da13575f3?auto=format&fit=crop&w=800&q=80',
    ],
    'Civil': [
        'https://images.unsplash.com/photo-1504307651254-35680f356dfd?auto=format&fit=crop&w=800&q=80',
        'https://images.unsplash.com/photo-1581094794329-c8112a89af12?auto=format&fit=crop&w=800&q=80',
    ],
    'Electrical': [
        'https://images.unsplash.com/photo-1473341304170-971dccb5ac1e?auto=format&fit=crop&w=800&q=80',
        'https://images.unsplash.com/photo-1581092580497-e0d23cbdf1dc?auto=format&fit=crop&w=800&q=80',
    ],
    'BioTech': [
        'https://images.unsplash.com/photo-1532187863486-abf9dbad1b69?auto=format&fit=crop&w=800&q=80',
        'https://images.unsplash.com/photo-1579154204601-01588f351e67?auto=format&fit=crop&w=800&q=80',
    ],
    'Chemical': [
        'https://images.unsplash.com/photo-1516549655169-df83a0774514?auto=format&fit=crop&w=800&q=80',
        'https://images.unsplash.com/photo-1581093588401-fbb62a02f120?auto=format&fit=crop&w=800&q=80',
    ]
}

LAB_TEMPLATES = {
    'IT': [('Advanced Cloud Computing Lab', 'Cloud & DevOps', 35), ('Cyber Security & Forensics Lab', 'Information Security', 30)],
    'Computer Science': [('AI & Deep Learning Center', 'AI & Machine Learning', 40), ('Data Science & Analytics Lab', 'Data Analytics', 30)],
    'EC': [('Embedded Systems & VLSI Lab', 'Electronics', 25), ('IoT & Sensor Systems Lab', 'IoT Hardware', 30)],
    'Mechanical': [('Robotics & Automation Center', 'Robotics', 20), ('3D Printing & Prototyping Lab', 'Manufacturing', 25)],
    'Civil': [('Advanced Material Testing Lab', 'Structural', 30), ('GIS & Surveying Lab', 'Geotechnical', 35)],
    'Electrical': [('Smart Grid & Power Systems Lab', 'Power Systems', 25), ('PLC & Process Automation Lab', 'Automation', 20)],
    'BioTech': [('Genetic Engineering Research Lab', 'Bio-Research', 20)],
    'Chemical': [('Process Control & Reaction Engineering', 'Chemical Engineering', 25)],
}

EQUIPMENT_TEMPLATES = {
    'IT': [
        ('NVIDIA A100 GPU Workstation', 'Hardware', 4500.00, 'Dual A100 80GB, 256GB RAM, 4TB NVMe SSD'),
        ('Dell PowerEdge R750 Rack Server', 'Servers', 6000.00, 'Dual Xeon Gold, 512GB RAM, 10GbE Network'),
        ('Cisco Catalyst 9300 Network Switch Kit', 'Networking', 1200.00, '48-Port PoE+, Managed Enterprise Switch'),
        ('Oculus Quest 3 VR Development Kit', 'Accessories', 800.00, '512GB VR Headset with Touch Plus Controllers'),
    ],
    'Computer Science': [
        ('Mac Studio M2 Ultra Workstation', 'Computers', 3800.00, 'Apple M2 Ultra 24-core CPU, 60-core GPU, 64GB RAM'),
        ('NVIDIA Jetson Orin Nano AI Developer Kit', 'IoT Hardware', 600.00, '40 TOPS AI Performance for Robotics'),
        ('Google Coral USB TPU Accelerator', 'Hardware', 350.00, 'Coprocessor for Edge Tensor Processing'),
        ('High-Speed Quantum Simulator Rig', 'Computers', 5500.00, 'Qiskit & Cirq Preconfigured Execution Nodes'),
    ],
    'EC': [
        ('Tektronix 100MHz Digital Storage Oscilloscope', 'Testing', 1800.00, '4-Channel 1GS/s Sampling Rate'),
        ('USB Logic Analyzer 32-Channel 500MHz', 'Testing', 950.00, 'High Speed Logic Pattern Analyzer'),
        ('Weller ESD-Safe Soldering Workstation', 'Hardware', 300.00, 'Digital Temp Control Station with Extraction'),
        ('Keysight RF Signal Generator 3GHz', 'Testing', 2200.00, 'Low Phase Noise Vector Signal Gen'),
    ],
    'Mechanical': [
        ('UltiMaker S5 Dual-Extrusion 3D Printer', 'Prototyping', 4200.00, '330x240x300mm Build Volume, Composite Ready'),
        ('Haas Mini Mill CNC Machining Center', 'Manufacturing', 18000.00, '6000 RPM Spindle, 10-Tool Automatic Changer'),
        ('Instron 5960 Universal Tensile Tester', 'Testing', 9500.00, '50kN Load Capacity Dual Column Rig'),
        ('KUKA Industrial Robotic Arm (6-DOF)', 'Robotics', 12500.00, '6kg Payload Reach, Teach Pendant Controller'),
    ],
    'Civil': [
        ('Leica TS07 Reflectorless Total Station', 'Surveying', 5000.00, '1-Second Angle Accuracy, Laser EDM'),
        ('Digital Concrete Compression Testing Machine', 'Testing', 6200.00, '2000kN Capacity Automatic Pacing Controller'),
        ('South Electronic Laser Theodolite', 'Surveying', 1800.00, '2-Second Accuracy with Optical Plummet'),
    ],
    'Electrical': [
        ('Fluke 435 Series II Power Quality Analyzer', 'Testing', 4800.00, 'Three-Phase Energy & Power Quality Logger'),
        ('Siemens S7-1200 PLC Automation Trainer', 'Automation', 3200.00, 'CPU 1214C DC/DC/DC with HMI Panel KTP700'),
        ('AC/DC Motor Generator Test Bench', 'Hardware', 5500.00, '3HP Variable Speed Dynamometer Setup'),
    ],
    'BioTech': [
        ('Thermo Fisher Applied Biosystems PCR Cycler', 'Testing', 5200.00, '96-Well Veriti Thermal Cycler'),
        ('Olympus Binocular Compound Microscope', 'Optical', 1400.00, '1000x Plan Achromat LED Illumination'),
        ('Eppendorf Refrigerated High-Speed Centrifuge', 'Hardware', 3800.00, '30-Place Rotor, 17,500 RPM'),
    ],
    'Chemical': [
        ('Agilent 8860 Gas Chromatograph System', 'Testing', 14000.00, 'FID Detector with Split/Splitless Injector'),
        ('Mettler Toledo Benchtop pH Meter Kit', 'Measuring', 450.00, 'Dual Channel pH/Ion Precision Meter'),
        ('IKA Magnetic Stirrer Hotplate Digital', 'Hardware', 250.00, '550°C Max Temp with PT1000 Temp Sensor'),
    ],
}

def clear_all_data():
    print("Clearing database...")
    Notification.objects.all().delete()
    Booking.objects.all().delete()
    Feedback.objects.all().delete()
    Maintenance.objects.all().delete()
    Equipment.objects.all().delete()
    Laboratory.objects.all().delete()
    Department.objects.all().delete()
    User.objects.all().delete()
    College.objects.all().delete()
    print("Database cleared.")

def run_seed():
    clear_all_data()

    # Passwords
    pass_super = make_password('admin123')
    pass_admin = make_password('admin123')
    pass_faculty = make_password('faculty123')
    pass_student = make_password('student123')

    # 1. Create Super Admin
    super_admin = User.objects.create(
        username='superadmin',
        email='admin@campuslab.edu',
        password=pass_super,
        role='SUPER_ADMIN',
        is_superuser=True,
        is_staff=True,
        first_name='Platform',
        last_name='Super Admin'
    )
    print(f"Created Super Admin: {super_admin.username}")

    colleges_list = []
    college_admins = []
    all_labs = []
    all_equipment = []

    # 2. Create Colleges & College Admins
    for c_info in COLLEGES_DATA:
        col = College.objects.create(
            name=c_info['name'],
            code=c_info['code'],
            city=c_info['city'],
            contact_email=c_info['email']
        )
        colleges_list.append(col)

        # College Admin
        admin_uname = f"{col.code.lower()}_admin"
        c_admin = User.objects.create(
            username=admin_uname,
            email=f"admin@{col.code.lower()}.edu.in",
            password=pass_admin,
            role='COLLEGE_ADMIN',
            college=col,
            is_staff=True,
            first_name=col.code,
            last_name='College Admin'
        )
        college_admins.append(c_admin)

        # Create Departments
        depts_objs = []
        for dept_name in DEPARTMENTS:
            d_obj = Department.objects.create(
                college=col,
                name=dept_name,
                head_name=f"Dr. {random.choice(['Shah', 'Patel', 'Sharma', 'Mehta', 'Joshi', 'Chaudhary'])}",
                contact_email=f"{dept_name.lower()}@{col.code.lower()}.edu.in"
            )
            depts_objs.append(d_obj)

        # Create Labs for College
        for dept_name, labs_tuples in LAB_TEMPLATES.items():
            dept_o = next((d for d in depts_objs if d.name == dept_name), depts_objs[0])
            img_choices = DEPT_IMAGES.get(dept_name, DEPT_IMAGES['IT'])

            for idx, (lab_title, l_type, cap) in enumerate(labs_tuples):
                mgr_uname = f"faculty_{dept_name.lower()[:3]}_{col.code.lower()}"
                if not User.objects.filter(username=mgr_uname).exists():
                    mgr = User.objects.create(
                        username=mgr_uname,
                        email=f"{mgr_uname}@{col.code.lower()}.edu.in",
                        password=pass_faculty,
                        role='LAB_MANAGER',
                        college=col,
                        department_obj=dept_o,
                        first_name='Prof.',
                        last_name=f"{dept_name} In-Charge"
                    )
                else:
                    mgr = User.objects.get(username=mgr_uname)

                lab_img = img_choices[idx % len(img_choices)]
                lab_obj = Laboratory.objects.create(
                    college=col,
                    department_obj=dept_o,
                    department=dept_name,
                    manager=mgr,
                    name=f"{col.code} {lab_title}",
                    lab_type=l_type,
                    capacity=cap,
                    location=f"Block {random.choice('ABCDEF')}, Room {random.randint(101, 505)}",
                    image_url=lab_img,
                    status='ACTIVE',
                    description=f"Advanced {lab_title} equipped for research, practical coursework, and industry projects at {col.name}."
                )
                all_labs.append(lab_obj)

                # Create Equipment inside Lab
                eq_items = EQUIPMENT_TEMPLATES.get(dept_name, EQUIPMENT_TEMPLATES['IT'])
                for eq_name, cat, cost, specs_str in eq_items:
                    eq_obj = Equipment.objects.create(
                        laboratory=lab_obj,
                        name=f"{eq_name} ({col.code})",
                        asset_code=f"{col.code}-{dept_name[:2].upper()}-EQ-{random.randint(100, 999)}",
                        serial_no=f"SN-{random.randint(100000, 999999)}",
                        category=cat,
                        purchase_date=date.today() - timedelta(days=random.randint(60, 900)),
                        cost=cost,
                        status='AVAILABLE',
                        condition=random.choice(['EXCELLENT', 'EXCELLENT', 'GOOD', 'GOOD', 'FAIR']),
                        requires_approval=random.choice([True, False]),
                        specs=specs_str,
                        image_url=lab_img
                    )
                    all_equipment.append(eq_obj)

    print(f"Generated {len(colleges_list)} Colleges, {len(all_labs)} Labs, {len(all_equipment)} Equipment items with department-matched visuals.")

    # 3. Create Students across colleges
    students = []
    password_hash = pass_student
    users_to_create = []

    for col in colleges_list:
        for i in range(1, 45): # 44 students per college ~264 students
            dept_name = random.choice(DEPARTMENTS)
            uname = f"student_{col.code.lower()}_{i:03d}"
            users_to_create.append(User(
                username=uname,
                email=f"{uname}@{col.code.lower()}.edu.in",
                password=password_hash,
                role='STUDENT',
                college=col,
                department=dept_name,
                enrollment_no=f"ENR{col.code}{2024000+i}",
                first_name=random.choice(['Rahul', 'Priya', 'Aarav', 'Ananya', 'Rohan', 'Sneha', 'Dev', 'Kavya', 'Manish', 'Neha']),
                last_name=random.choice(['Patel', 'Shah', 'Mehta', 'Sharma', 'Verma', 'Trivedi', 'Joshi', 'Chaudhary', 'Desai'])
            ))

    User.objects.bulk_create(users_to_create)
    students = list(User.objects.filter(role='STUDENT'))
    print(f"Created {len(students)} Students across colleges.")

    # 4. Create Historical & Current Bookings (1,800+)
    print("Generating 1,800+ bookings across colleges...")
    bookings_to_create = []
    base_date = date.today() - timedelta(days=365)

    for i in range(1800):
        student = random.choice(students)
        college_eqs = [eq for eq in all_equipment if eq.laboratory.college == student.college]
        if not college_eqs:
            college_eqs = all_equipment
        eq = random.choice(college_eqs)

        b_date = base_date + timedelta(days=random.randint(0, 365))
        h_start = random.randint(9, 16)
        h_end = h_start + random.choice([1, 2])

        start_t = time(h_start, 0)
        end_t = time(h_end, 0)

        rand_val = random.random()
        if b_date < date.today():
            status = 'COMPLETED' if rand_val < 0.88 else ('CANCELLED' if rand_val < 0.94 else 'REJECTED')
        else:
            status = 'PENDING' if rand_val < 0.60 else 'APPROVED'

        bookings_to_create.append(Booking(
            student=student,
            equipment=eq,
            laboratory=eq.laboratory,
            college=eq.laboratory.college,
            booking_date=b_date,
            start_time=start_t,
            end_time=end_t,
            purpose=random.choice([
                'Final year dissertation lab work', 
                'Practical experiment assignment', 
                'Research simulation & model training', 
                'Group project prototype testing'
            ]),
            status=status
        ))

        if len(bookings_to_create) == 500:
            Booking.objects.bulk_create(bookings_to_create)
            bookings_to_create = []

    if bookings_to_create:
        Booking.objects.bulk_create(bookings_to_create)

    print("1,800+ Bookings created.")

    # 5. Create Feedback Logs & Maintenance Records
    completed_bookings = list(Booking.objects.filter(status='COMPLETED')[:400])
    for b in completed_bookings:
        if random.random() < 0.5:
            Feedback.objects.create(
                student=b.student,
                equipment=b.equipment,
                rating=random.choice([5, 5, 4, 5, 4, 3, 5]),
                comment=random.choice([
                    'Equipment performed smoothly with zero latency.', 
                    'Great lab facility and well calibrated rig.', 
                    'Clean setup and high precision instrumentation.', 
                    'Working in excellent condition for research.'
                ])
            )

    # Maintenance Logs
    for eq in random.sample(all_equipment, 35):
        Maintenance.objects.create(
            equipment=eq,
            service_date=date.today() - timedelta(days=random.randint(5, 60)),
            issue=random.choice(['Routine calibration checkup', 'Power supply fuse replacement', 'Firmware patch update', 'Sensor alignment']),
            severity=random.choice(['LOW', 'MEDIUM', 'HIGH']),
            cost=random.randint(150, 1800),
            status=random.choice(['COMPLETED', 'IN_PROGRESS'])
        )

    print("Complete Multi-College Dataset Seeding Finished!")

if __name__ == '__main__':
    run_seed()
