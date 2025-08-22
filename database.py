#!/usr/bin/env python3
import psycopg2


#####################################################
##  Database Connection
#####################################################

'''
Connect to the database using the connection string
'''
def openConnection():
    # connection parameters - ENTER YOUR LOGIN AND PASSWORD HERE

    myHost = "localhost"
    userid = "nx99x"
    passwd = "University1"
    dbname = "mydatabase"
    
    # Create a connection to the database
    conn = None
    try:
        # Parses the config file and connects using the connect string
        conn = psycopg2.connect(database="mydatabase",   # use the DB name you set in Docker
                                user=userid,
                                password=passwd,
                                host=myHost,
                                port=5432)

    except psycopg2.Error as sqle:
        print("psycopg2.Error : ", sqle.pgerror)
    
    # return the connection to use
    return conn

'''
Validate salesperson based on username and password
'''
def checkLogin(login, password):
    conn = openConnection()
    result = None

    try: 
        with conn.cursor() as cur:
            query = '''
                SELECT username, firstname, lastname
                FROM salesperson
                WHERE LOWER(username) = LOWER(%s) AND password = %s
            '''
            cur.execute(query,(login, password))
            row = cur.fetchone()

            if row is not None:
                result = list(row)
            print("SQL row result:", row)


    except psycopg2.Error as e:
        print("Problem connecting to database:", e)
        
    finally:
        # if the database connection was open, close it. 
        if conn is not None:
            conn.close()


    return result


"""
    Retrieves the summary of car sales.

    This method fetches the summary of car sales from the database and returns it 
    as a collection of summary objects. Each summary contains key information 
    about a particular car sale.

    :return: A list of car sale summaries.
"""


def getCarSalesSummary():
    conn = openConnection()
    result = []

    if conn is None:
        print("Failed to connect to the database.")
        return 
    
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM fn_get_sales_summary();")
            rows = cur.fetchall()

            result = [
                {
                    "make": row[0],
                    "model": row[1],
                    "availableUnits": row[2],
                    "soldUnits": row[3],
                    "soldTotalPrices": float(row[4] if row[4] is not None else 0.0),
                    "lastPurchaseAt": row[5].strftime('%d-%m-%Y') if row[5] is not None else None

                }
                for row in rows
            ]
        
    except psycopg2.Error as e:
        print("Database error:", e)
    
    finally:
        if conn:
            conn.close()

    return result



   
"""
    Finds car sales based on the provided search string.

    This method searches the database for car sales that match the provided search 
    string. See assignment description for search specification

    :param search_string: The search string to use for finding car sales in the database.
    :return: A list of car sales matching the search string.
"""
def findCarSales(searchString):
    conn = openConnection()
    result = []

    try:
        with conn.cursor() as cur:
            query = '''
                SELECT 
                    cs.CarSaleID,
                    mk.MakeName, 
                    md.ModelName, 
                    cs.BuiltYear, 
                    cs.Odometer, 
                    cs.Price, 
                    cs.IsSold, 
                    TO_CHAR(cs.SaleDate, 'DD-MM-YYYY') AS SaleDate,
                    CONCAT_WS(' ',c.FirstName,c.LastName) AS Buyer,
                    CONCAT_WS(' ',sp.FirstName,sp.LastName) AS Salesperson
                FROM CarSales cs
                JOIN Make mk USING(MakeCode)
                JOIN Model md USING(ModelCode)
                LEFT JOIN Customer c ON cs.BuyerID = c.CustomerID
                LEFT JOIN Salesperson sp ON cs.SalespersonID = sp.UserName
                WHERE(
                    LOWER(mk.MakeName) LIKE LOWER(%s) OR
                    LOWER(md.ModelName) LIKE LOWER(%s) OR
                    LOWER(CONCAT_WS(' ', c.FirstName, c.LastName)) LIKE LOWER(%s) OR
                    LOWER(CONCAT_WS(' ', sp.FirstName, sp.LastName)) LIKE LOWER(%s))
                AND (
                    cs.IsSold = FALSE 
                    OR (cs.IsSold = TRUE AND cs.SaleDate >= CURRENT_DATE - INTERVAL'3 years'))
                ORDER BY
                    cs.IsSold ASC,
                    cs.SaleDate ASC,
                    mk.MakeName ASC,
                    md.ModelName ASC
                '''
            wildcard = f'%{searchString}%'
            cur.execute(query,(wildcard,wildcard,wildcard,wildcard))
            rows = cur.fetchall()
            result = [
            {
                "carsale_id": row[0],
                "make": row[1],
                "model": row[2],
                "builtYear": row[3],
                "odometer": row[4],
                "price": row[5],
                "isSold": row[6],
                "sale_date": row[7] if row[7] is not None else "",
                "buyer": row[8] if row[8] is not None else "",
                "salesperson": row[9] if row[9] is not None else ""
            }
            for row in rows
            ]

    except psycopg2.Error as e:
        print("Error in findCarSales:",e)

    finally:
        if conn:
            conn.close()

    return result






"""
    Adds a new car sale to the database.

    This method accepts a CarSale object, which contains all the necessary details 
    for a new car sale. It inserts the data into the database and returns a confirmation 
    of the operation.

    :param car_sale: The CarSale object to be added to the database.
    :return: A boolean indicating if the operation was successful or not.
"""


def addCarSale(make, model, builtYear, odometer, price):
    conn = openConnection()
    success = False

    if conn is None:
        print("Failed to connect to the database.")
        return False
    
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT addCarSale(%s,%s,%s,%s,%s);",(make, model, builtYear, odometer, price))
            conn.commit()
            success = True
    
    except psycopg2.Error as e:
        print("Error in addCarSale:", e)
        if conn is not None:
            conn.rollback()

    finally:
        if conn is not None:
            conn.close()

    return success


"""
    Updates an existing car sale in the database.

    This method updates the details of a specific car sale in the database, ensuring
    that all fields of the CarSale object are modified correctly. It assumes that 
    the car sale to be updated already exists.

    :param car_sale: The CarSale object containing updated details for the car sale.
    :return: A boolean indicating whether the update was successful or not.
"""


def updateCarSale(carsaleid, customer, salesperson, saledate):
    conn = openConnection()
    success = False

    try:
        with conn.cursor() as cur:

            customer = customer.strip()
            if customer == "":
                customer_id = None
            else:
                cur.execute("SELECT CustomerID FROM Customer WHERE LOWER(CONCAT(FirstName, ' ', LastName)) = LOWER(%s)", (customer,))
                row = cur.fetchone()
                if row is None:
                    return False
                customer_id = row[0]

            salesperson = salesperson.strip()
            if salesperson == "":
                salesperson_id = None
            else:
                cur.execute("SELECT UserName FROM Salesperson WHERE LOWER(CONCAT(FirstName, ' ', LastName)) = LOWER(%s)", (salesperson,))
                row = cur.fetchone()
                if row is None:
                    return False
                salesperson_id = row[0]

            sale_date = saledate.strip() or None
            if saledate == "":
                sale_date = None

            is_sold = customer_id is not None and salesperson_id is not None and sale_date is not None


            query = '''
                UPDATE CarSales
                SET BuyerID = %s,
                    SalespersonID = %s,
                    SaleDate = %s,
                    IsSold = (
                        %s IS NOT NULL AND
                        %s IS NOT NULL AND
                        %s IS NOT NULL AND
                        %s::date <= CURRENT_DATE
                    )
                WHERE CarSaleID = %s
            '''
            cur.execute(query, (customer_id, salesperson_id, sale_date, customer_id, salesperson_id, sale_date, sale_date, carsaleid))
            success = cur.rowcount == 1
            conn.commit()

    except psycopg2.Error:
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()

    return success

# docker run --name my-postgres \
#   -e POSTGRES_USER=nx99x \
#   -e POSTGRES_PASSWORD=University1 \
#   -e POSTGRES_DB=mydatabase \
#   -p 5432:5432 \
#   -d postgres


# docker exec -it my-postgres psql -U nx99x -d mydatabase
