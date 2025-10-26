import sys
import os
import grpc
from concurrent import futures
import inventory_pb2
import inventory_pb2_grpc
import auth


# In-memory inventory
inventory_data = {
    1: {"name": "Laptop", "description": "Portable PC", "quantity": 10, "price": 75000},
    2: {"name": "Smartphone", "description": "Android phone", "quantity": 25, "price": 30000},
    3: {"name": "Wireless Mouse", "description": "Optical mouse", "quantity": 50, "price": 800},
    4: {"name": "Headphones", "description": "Noise-cancelling", "quantity": 15, "price": 2500},
    5: {"name": "Keyboard", "description": "Mechanical keyboard", "quantity": 20, "price": 1500},
}

# Inventory Service
class InventoryServiceServicer(inventory_pb2_grpc.InventoryServiceServicer):

    def validate(self, token, context, allowed_roles=None):
        valid, username, role = auth.validate_token(token)
        if not valid:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details("Invalid or expired token")
            return False, username, role

        if allowed_roles and role not in allowed_roles:
            context.set_code(grpc.StatusCode.PERMISSION_DENIED)
            context.set_details(f"RPC not allowed for role: {role}")
            return False, username, role

        return True, username, role

    # LOGIN
    def Login(self, request, context):
        success, token, role = auth.authenticate(request.username, request.password)
        if success:
            role_enum = inventory_pb2.Role.CUSTOMER if role=="customer" else inventory_pb2.Role.PRODUCER
            return inventory_pb2.LoginResponse(success=True, message=f"Welcome {request.username}!", role=role_enum, token=token)
        return inventory_pb2.LoginResponse(success=False, message="Invalid username or password", role=inventory_pb2.Role.UNKNOWN, token="")

    # CUSTOMER RPCs
    def GetAllItems(self, request, context):
        valid, _, role = self.validate(request.token, context, allowed_roles=["customer","producer"])
        if not valid:
            return inventory_pb2.GetAllResponse(items=[])

        items = []
        for item_id, item in inventory_data.items():
            items.append(inventory_pb2.Item(
                id=str(item_id), name=item["name"], description=item.get("description",""),
                quantity=item["quantity"], price=item["price"]
            ))
        return inventory_pb2.GetAllResponse(items=items)

    def GetItem(self, request, context):
        valid, _, role = self.validate(request.token, context, allowed_roles=["customer","producer"])
        if not valid:
            return inventory_pb2.GetItemResponse()

        item = inventory_data.get(int(request.item_id))
        if item:
            return inventory_pb2.GetItemResponse(item=inventory_pb2.Item(
                id=request.item_id, name=item["name"], description=item.get("description",""),
                quantity=item["quantity"], price=item["price"]
            ))
        context.set_code(grpc.StatusCode.NOT_FOUND)
        context.set_details("Item not found")
        return inventory_pb2.GetItemResponse()

    def OrderItem(self, request, context):
        valid, _, role = self.validate(request.token, context, allowed_roles=["customer"])
        if not valid:
            return inventory_pb2.OrderItemResponse(success=False, message="Invalid token or role", total_price=0.0)

        item = inventory_data.get(int(request.item_id))
        if not item:
            return inventory_pb2.OrderItemResponse(success=False, message="Item not found", total_price=0.0)

        if item["quantity"] >= request.quantity:
            item["quantity"] -= request.quantity
            total_price = request.quantity * item["price"]
            return inventory_pb2.OrderItemResponse(success=True, message=f"Order placed for {request.quantity} x {item['name']}", total_price=total_price)
        return inventory_pb2.OrderItemResponse(success=False, message="Insufficient stock", total_price=0.0)

    # PRODUCER RPCs
    def AddItem(self, request, context):
        valid, _, role = self.validate(request.token, context, allowed_roles=["producer"])
        if not valid:
            return inventory_pb2.AddItemResponse(success=False, message="Invalid token or role")

        new_id = max(inventory_data.keys()) + 1
        inventory_data[new_id] = {"name": request.name, "description": request.description, "quantity": request.quantity, "price": request.price}
        return inventory_pb2.AddItemResponse(success=True, message=f"Added new item: {request.name}")

    def UpdateItem(self, request, context):
        valid, _, role = self.validate(request.token, context, allowed_roles=["producer"])
        if not valid:
            return inventory_pb2.UpdateItemResponse(success=False, message="Invalid token or role")

        item = inventory_data.get(int(request.id))
        if item:
            item["quantity"] += request.quantity
            item["price"] = request.price
            return inventory_pb2.UpdateItemResponse(success=True, message=f"Updated {item['name']} with +{request.quantity} stock.")
        return inventory_pb2.UpdateItemResponse(success=False, message="Item not found")

# SERVER SETUP
def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    inventory_pb2_grpc.add_InventoryServiceServicer_to_server(InventoryServiceServicer(), server)
    server.add_insecure_port("[::]:50051")
    print(" Inventory gRPC server running on port 50051")
    server.start()
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
