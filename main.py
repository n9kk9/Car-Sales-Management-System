from routes import *

# Starting the Python application
if __name__ == '__main__':
    # Step 1: Change this port number if needed
    PORT_NUMBER = 5001

    print("-"*70)
    print("""Welcome to The Sydney Automotive Group.\n
             Please open your browser to:
             http://127.0.0.1:{}""".format(PORT_NUMBER))
    print("-"*70)
    # Note, you're going to have to change the PORT number
    app.run(debug=True, host='0.0.0.0', port=PORT_NUMBER)

# docker cp /Users/nikkinguyen003gmail.com/Desktop/Assignment2_PythonSkeleton/SAGschema.sql my-postgres:/docker-entrypoint-initdb.d/SAGschema.sql
# docker exec my-postgres rm /Users/nikkinguyen003gmail.com/Desktop/Assignment2_PythonSkeleton/SAGschema.sql
# docker exec my-postgres rm /my-postgres:/docker-entrypoint-initdb.d/SAGschema.sql