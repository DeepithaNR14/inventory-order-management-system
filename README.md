# Stockroom | Inventory & Order Management System
JBAS internship • Team 4 • Python Flask, SQLite, HTML, CSS and JavaScript

## Run on Windows
Extract the entire ZIP to a writable folder. Install Python 3.11–3.13 with pip. Double-click Start.bat and wait for Flask to start. Internet is needed to install Flask the first time. Keep the terminal open and visit http://127.0.0.1:8004 in Chrome or Edge. Stop with Ctrl+C. If port 8004 is occupied change the port at the bottom of app.py and use that port in your browser.

Manual setup for macOS/Linux from the extracted folder:

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python app.py

On Windows Command Prompt use py -3 for the first command and .venv\Scripts\activate.bat for the second.

## Accounts
Select Admin or Staff. Both demo accounts use Team4Demo! as the password.
Both roles can receive stock, view history, manage orders and export reports. Only Admin can create or edit products and write off damaged units. Use fictional data only. This local classroom server has shared demo credentials. Do not expose it to the internet.

## Five-minute demonstration
1. Sign in as Admin. Five products appear. The optical mouse and USB hub need replenishment. Receive 5 USB hubs against delivery reference IN-01. The hub leaves the alert list.
2. Choose New order. Enter a fictional customer, 2 wireless keyboards and 1 USB-C cable. The total should be ₹2,847.50. Reserve stock. Available quantities drop to 12 and 29.
3. Under Orders open View. Print or save the order summary as a PDF. Cancel the pending order. Quantities return to 14 and 30. Inspect Stock history for the reversal.
4. Place another order for 2 mice and complete it. Completed sales increase by ₹898.00. Four mice remain. Completed and cancelled orders are final.
5. Create a product, change its selling price, then write off one damaged unit with a reason. Sign in as Staff to compare permissions.
6. Search each tab and export CSV. Exports include all rows on that tab regardless of search. Open using UTF-8.

## Design and testing
- app.py creates stock.db on first start and implements server-rendered routes. templates holds the forms and printable summary. static contains the CSS and browser logic.
- Products store SKU, name, supplier, category, price in paise, alert threshold and available units. Alerts trigger at or below the threshold. Available at retail uses current selling prices. It is neither cost valuation nor profit.
- Each order has one or more lines with saved product labels and prices. A pending order immediately reduces available stock. Completion adds to sales with no further stock deduction. Cancellation restores all quantities once. All changes for one order use a single SQLite transaction.
- Movements store signed quantity, balance, actor, reason and time in IST. Order summaries exclude taxes and payments. This project does not issue GST invoices.
- Run python test_stock.py from an activated environment or .venv\Scripts\python.exe test_stock.py on Windows. Tests use an isolated temporary database and cover access, duplicate SKUs, receiving, adjustments, overselling, price history, cancellation, completion, rendered pages and reports.
- Restarting signs users out. Records persist in stock.db. To reset the demo, stop the server and move stock.db to a private backup location before restarting. Exclude databases and .venv when sharing the project.
