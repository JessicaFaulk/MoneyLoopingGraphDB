from neo4j import GraphDatabase

# Authenticate
URI = "bolt://localhost:7687"
AUTH = ("neo4j", "password123")

class FraudDetector:
    def __init__(self, uri, auth):
        self.driver = GraphDatabase.driver(uri, auth=auth)

    def close(self):
        self.driver.close()

    def run_full_audit(self):
        print("STARTING GRAPH-BASED FRAUD AUDIT...")
        print("="*40)
        
        with self.driver.session() as session:
            # Task 1: Detect Circular Money Laundering
            print("\n[REPORT 1: CIRCULAR TRANSFER LOOPS]")
            loops = session.execute_read(self._find_circular_loops)
            if not loops:
                print("✅ No circular loops detected.")
            for loop in loops:
                print(f"🚩 SUSPECT: {loop['suspect_name']} | "
                      f"Total Laundered: ${loop['total_money']:,} | "
                      f"Hops: {loop['hops']}")

            # Task 2: Detect Synthetic Identity Clusters
            print("\n[REPORT 2: SYNTHETIC IDENTITY CLUSTERS]")
            clusters = session.execute_read(self._find_identity_clusters)
            if not clusters:
                print("✅ No identity clusters detected.")
            for cluster in clusters:
                print(f"🚩 COLLISION: Phone {cluster['shared_phone']} "
                      f"is linked to {cluster['collision_count']} different names: "
                      f"{', '.join(cluster['names'])}")

    @staticmethod
    def _find_circular_loops(tx):
        """Finds accounts that move money in circles (3-5 hops)."""
        query = """
        MATCH path = (a:Account)-[:TRANSFERRED*3..5]->(a)
        MATCH (p:Person)-[:OWNS]->(a)
        RETURN 
            p.name AS suspect_name,
            length(path) AS hops,
            reduce(s = 0, t in relationships(path) | s + t.amount) AS total_money
        ORDER BY total_money DESC
        """
        result = tx.run(query)
        return [record.data() for record in result]

    @staticmethod
    def _find_identity_clusters(tx):
        """Finds multiple people sharing the same phone node."""
        query = """
        MATCH (ph:PhoneNumber)<-[:HAS_PHONE]-(p:Person)
        WITH ph, collect(p.name) AS names, count(p) AS count
        WHERE count > 1
        RETURN 
            ph.number AS shared_phone,
            names,
            count AS collision_count
        ORDER BY collision_count DESC
        """
        result = tx.run(query)
        return [record.data() for record in result]

if __name__ == "__main__":
    detector = FraudDetector(URI, AUTH)
    try:
        detector.run_full_audit()
    finally:
        detector.close()
        print("\n" + "="*40)
        print("Audit Complete.")