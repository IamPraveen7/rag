from src.search import RAGSearch

if __name__ == "__main__":
    rag_search = RAGSearch()

    while True:
        query = input("Query: ")
        response = rag_search.search_and_chat(query, top_k=3)
        print(len(response))
        print("Answer: ", response["answer"])
        print("\nUser query: ", response["original_copy"])
        print("\nSearched in vectordb: ", response["vector_search_query"])
        print("\nChat History: ")
        for r in response["chat_history"]:
            print(r)

        user_ip = input("Do you want to continue(y/n): ")
        if user_ip.lower() != "y":
            break