import time
from neo4j import GraphDatabase
from faker import Faker

# --- CONFIGURATION ---
URI = "bolt://localhost:7687"
AUTH = ("neo4j", "password123")  # Matches your docker-compose.yml
fake = Faker()

class DataSeeder:
    def __init__(self, uri, auth):
        """Initializes the connection to the Neo4j database."""
        self.driver = GraphDatabase.driver(uri, auth=auth)
        self.verify_connection()

    def verify_connection(self):
        """Checks if the database is ready before seeding."""
        try:
            self.driver.verify_connectivity()
        except Exception as e:
            print(f" Connection failed: {e}")
            exit(1)

    def close(self):
        """Closes the database connection."""
        self.driver.close()

    def clear_database(self):
        """Wipes the database so every run starts fresh."""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print(" Database cleaned.")

    def seed_all(self):
        """Main execution method for seeding data."""
        self.clear_database()
        with self.driver.session() as session:
            # Step 1: Honest Data
            print("Generating 50 honest accounts...")
            session.execute_write(self._create_honest_network)

            # Step 2: Part 1 - Circular Loop Fraud
            print("Injecting circular transfer loop (A -> B -> C -> A)...")
            session.execute_write(self._create_fraud_loop)

            # Step 3: Part 2 - Synthetic Identity Cluster
            print("Injecting synthetic identity cluster (shared phone)...")
            session.execute_write(self._create_synthetic_identities)

    @staticmethod
    def _create_honest_network(tx):
        """Creates 50 random people and accounts. tx is used for placeholder for the transactions we are building"""
        for _ in range(50):
            tx.run("""
                CREATE (p:Person {name: $name, city: $city, phone: $phone})
                CREATE (a:Account {id: $acc_id, balance: $balance})
                CREATE (p)-[:OWNS]->(a)
            """, 
            name=fake.name(), 
            city=fake.city(), 
            phone=fake.phone_number(),
            acc_id=fake.iban(), 
            balance=fake.random_int(100, 10000))

    @staticmethod
    def _create_fraud_loop(tx):
        """Creates a hidden circular money-laundering triangle."""
        tx.run("""
            CREATE (p1:Person {name: 'Alpha User'})-[:OWNS]->(a1:Account {id: 'FRAUD-001'})
            CREATE (p2:Person {name: 'Beta User'})-[:OWNS]->(a2:Account {id: 'FRAUD-002'})
            CREATE (p3:Person {name: 'Gamma User'})-[:OWNS]->(a3:Account {id: 'FRAUD-003'})
            
            CREATE (a1)-[:TRANSFERRED {amount: 2000}]->(a2)
            CREATE (a2)-[:TRANSFERRED {amount: 2000}]->(a3)
            CREATE (a3)-[:TRANSFERRED {amount: 2000}]->(a1)
        """)

    @staticmethod
    def _create_synthetic_identities(tx):
        """Creates a cluster where multiple people share one Phone node."""
        shared_phone = "555-0199"
        suspects = ["James T. Smith", "James Smith", "Jim Smith"]
        
        # 1. Create the single shared Phone node first
        tx.run("MERGE (ph:PhoneNumber {number: $phone})", phone=shared_phone)
        
        for name in suspects:
            # 2. Create the person and their account
            # 3. Connect the person to the SHARED phone node
            tx.run("""
                MATCH (ph:PhoneNumber {number: $phone})
                CREATE (p:Person {name: $name})
                CREATE (a:Account {id: $acc_id, balance: 100})
                CREATE (p)-[:OWNS]->(a)
                CREATE (p)-[:HAS_PHONE]->(ph)
            """, name=name, phone=shared_phone, acc_id=f"SYN-{name.split()[0].upper()}")

if __name__ == "__main__":
    seeder = DataSeeder(URI, AUTH)
    try:
        seeder.seed_all()
        print("\n✅ SUCCESS: All data types seeded into Neo4j.")
    finally:
        seeder.close()