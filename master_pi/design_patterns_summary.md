# Design Patterns Summary Document
## PIoT Classroom Management System - Group 24

## Pattern 1: Singleton (Taught in Week 5 Lecture)

### What pattern was used
Singleton ensures a class has only one instance with a global access point.

### Where and how it was implemented
Applied to DatabaseUtils class in master_pi/database_utils.py. The __new__ method checks if an instance exists before creating a new one, ensuring all components share one database connection.

### Why this pattern was suitable
- Master Pi runs Flask, socket server, and MQTT publisher all needing database access
- Multiple connections waste resources and hit Google Cloud SQL connection limits
- Singleton ensures one shared connection across the application

### Challenges or alternatives considered
- Alternative: Connection pooling (more complex, better for high concurrency)
- Challenge: Handling dropped connections, solved with None check in __new__

## Pattern 2: State (NEW - Not Taught in Lectures)

### What pattern was used
State pattern allows an object to change behavior when its internal state changes.

### Where and how it was implemented
Applied to room status in master_pi/room_state.py. Each status (Available, In Use, Maintenance, Fault) is a separate class implementing RoomState interface. RoomContext holds current state and delegates behavior.

### Why this pattern was suitable
- Rooms have distinct statuses with different rules: Available can be booked, Fault cannot
- State transitions have rules: Fault can only go to Maintenance or Available, not In Use
- Without State pattern, logic requires complex if-else chains throughout code
- Each state encapsulates its own transition rules, booking permissions, and display colors

### Challenges or alternatives considered
- Alternative: String-based status with if-else (simpler but violates Open/Closed Principle)
- Alternative: Strategy pattern (similar but for interchangeable algorithms, not lifecycle)
- Challenge: Integrating with database string storage while using State objects in memory
- Solution: STATE_MAP dictionary maps database strings to State classes
