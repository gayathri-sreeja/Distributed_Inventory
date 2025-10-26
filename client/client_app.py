import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "server")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "llm_server")))

import grpc
import inventory_pb2
import inventory_pb2_grpc
import llm_pb2
import llm_pb2_grpc
# Server addresses
INVENTORY_SERVER = "localhost:50051"
LLM_SERVER = "localhost:50052"

def run():
    # Inventory gRPC stub
    inv_channel = grpc.insecure_channel(INVENTORY_SERVER)
    inv_stub = inventory_pb2_grpc.InventoryServiceStub(inv_channel)

    # LLM gRPC stub
    llm_channel = grpc.insecure_channel(LLM_SERVER)
    llm_stub = llm_pb2_grpc.LLMServiceStub(llm_channel)

    print("=== Inventory Client ===")
    username = input("username: ").strip()
    password = input("password: ").strip()

    # Login
    resp = inv_stub.Login(inventory_pb2.LoginRequest(username=username, password=password))
    if not resp.success:
        print("Login failed:", resp.message)
        return

    role = resp.role
    token = resp.token
    print(" ", resp.message)
    print(f"Role: {inventory_pb2.Role.Name(role)}")
    print(f"Session token: {token}\n")

    # Allowed commands based on role
    allowed_cmds = {
        inventory_pb2.Role.CUSTOMER: ["get_all", "get_item", "order", "llm", "logout", "exit"],
        inventory_pb2.Role.PRODUCER: ["get_all", "get_item", "restock", "llm", "logout", "exit"]
    }.get(role, ["logout", "exit"])

    while True:
        print(f"\nCommands: {', '.join(allowed_cmds)}")
        cmd = input("cmd> ").strip().lower()
        if cmd not in allowed_cmds:
            print(" Command not allowed for your role.")
            continue

        
        # Customer commands
        if cmd == "get_all":
            try:
                r = inv_stub.GetAllItems(inventory_pb2.GetAllRequest(token=token))
                for it in r.items:
                    print(f"{it.id} | {it.name} | qty={it.quantity} | price={it.price}")
            except grpc.RpcError as e:
                print(" Error fetching items:", e.details())

        elif cmd == "get_item":
            iid = input("item_id: ").strip()
            try:
                r = inv_stub.GetItem(inventory_pb2.GetItemRequest(item_id=iid, token=token))
                it = r.item
                print(f"{it.id} | {it.name} | qty={it.quantity} | price={it.price}")
            except grpc.RpcError as e:
                print("Error fetching item:", e.details())

        elif cmd == "order" and role == inventory_pb2.Role.CUSTOMER:
            iid = input("item_id: ").strip()
            qty = int(input("quantity: ").strip())
            try:
                r = inv_stub.OrderItem(inventory_pb2.OrderItemRequest(item_id=iid, quantity=qty, token=token))
                print(f"-> {r.message} | Total: {r.total_price}")
            except grpc.RpcError as e:
                print("Error placing order:", e.details())

       
        # Producer commands
        elif cmd == "restock" and role == inventory_pb2.Role.PRODUCER:
            iid = input("item_id (leave blank to add new): ").strip()
            try:
                if iid:
                    qty = int(input("quantity: ").strip())
                    price = float(input("price: ").strip())
                    r = inv_stub.UpdateItem(inventory_pb2.UpdateItemRequest(id=iid, quantity=qty, price=price, token=token))
                else:
                    name = input("name: ").strip()
                    desc = input("description: ").strip()
                    qty = int(input("quantity: ").strip())
                    price = float(input("price: ").strip())
                    r = inv_stub.AddItem(inventory_pb2.AddItemRequest(name=name, description=desc, quantity=qty, price=price, token=token))
                print(f"-> {r.message}")
            except grpc.RpcError as e:
                print("Error updating inventory:", e.details())

        
        # LLM commands
        
        elif cmd == "llm":
            q = input("LLM query text: ").strip()
            role_str = "customer" if role == inventory_pb2.Role.CUSTOMER else "producer"
            try:
                r = llm_stub.GetPrediction(llm_pb2.LLMRequest(text=q, role=role_str))
                print(f"-> {r.reply}")
            except grpc.RpcError as e:
                print(" Error with LLM server:", e.details())

        # Logout / Exit
        
        elif cmd == "logout":
            print("Logging out...")
            break

        elif cmd == "exit":
            print("Exiting client.")
            break


if __name__ == "__main__":
    run()
