# llm_server/llm_server.py
import grpc
from concurrent import futures
import time
import random
import re
import llm_pb2
import llm_pb2_grpc

class LLMService(llm_pb2_grpc.LLMServiceServicer):
    def GetPrediction(self, request, context):
        text = request.text.lower().strip()
        role = request.role.lower()
        reply = ""

        # Dummy inventory 
        inventory = {
            "1": {"name": "Laptop", "stock": 5, "price": 80000},
            "2": {"name": "Smartphone", "stock": 30, "price": 25000},
            "3": {"name": "Mouse", "stock": 100, "price": 500},
            "4": {"name": "Headphones", "stock": 10, "price": 1500},
        }

        # CUSTOMER QUERIES 
        if role == "customer":

            # Check for inventory summary
            if re.search(r"(summary|overall|overview|stock status)", text):
                reply = (
                    " Customer Inventory Summary:\n"
                    "- Total items: 120\n"
                    "- Low-stock: 3 items\n"
                    "- Status: Sufficient"
                )

            # Check for recommendations
            elif re.search(r"(recommend|cheap|suggest|buy|affordable)", text):
                reply = (
                    "Based on current prices, I recommend:\n"
                    "- Wireless Mouse (₹500)\n"
                    "- Keyboard (₹800)\n"
                    "Both are in stock and budget-friendly!"
                )

            # Check for item-specific queries
            elif re.search(r"(item|id|check|details|show|info)", text):
                match = re.search(r"\bitem\s*(\d+)\b", text)
                if not match:
                    match = re.search(r"\b(\d+)\b", text)
                if match:
                    item_id = match.group(1)
                    item = inventory.get(item_id)
                    if item:
                        reply = (
                            f" Item {item_id}: {item['name']}\n"
                            f" Price: ₹{item['price']}\n"
                            f" Stock: {item['stock']}"
                        )
                    else:
                        reply = f" Sorry, item ID {item_id} not found in inventory."
                else:
                    reply = "Could you specify which item ID you'd like to check?"

            else:
                reply = (
                    "I'm here to help! You can ask things like:\n"
                    "- 'Can you give me a summary?'\n"
                    "- 'Show me cheap items'\n"
                    "- 'Please check item 2'"
                )

        # PRODUCER QUERIES 
        elif role == "producer":

            if re.search(r"(restock|low stock|need supply|refill)", text):
                reply = (
                    "Restock needed for:\n"
                    "- Laptop (ID:1) → 50 units\n"
                    "- Headphones (ID:4) → 30 units"
                )

            elif re.search(r"(summary|status|overview)", text):
                reply = (
                    " Producer Summary:\n"
                    "- Total items: 120\n"
                    "- Low-stock: 3 items\n"
                    "- Profit margin:  High"
                )

            elif re.search(r"(forecast|demand|trend|prediction)", text):
                reply = (
                    "Demand Forecast:\n"
                    "- Laptop: +20%\n"
                    "- Smartphone: +15%\n"
                    "- Mouse: +5%"
                )

            else:
                reply = (
                    "Producer assistant ready. Try asking:\n"
                    "- 'Show me stock summary'\n"
                    "- 'What items need restock?'\n"
                    "- 'Give me demand forecast'"
                )

        # ------------------ UNKNOWN ROLE ------------------
        else:
            reply = " Unknown role. Please log in as 'customer' or 'producer'."

        return llm_pb2.LLMResponse(reply=reply)



def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    llm_pb2_grpc.add_LLMServiceServicer_to_server(LLMService(), server)
    server.add_insecure_port("[::]:50052")
    server.start()
    print(" LLM Server running on port 50052")
    try:
        while True:
            time.sleep(86400)
    except KeyboardInterrupt:
        print("\nShutting down LLM server")
        server.stop(0)


if __name__ == "__main__":
    serve()
