# SUT Error Cases
## API
### create account
- create a soft-deleted account
- register the same email with different letter casing
- Invalid characters in email
- sql injection in email
### update account
- update a soft-deleted account
- update other user's account
### delete account
- delete a soft-deleted account
- delete other user's account
### login
- login a soft-deleted account
### list orders
- display one or two other users' orders in the whole list
### create order
- use a soft-deleted account to create an order
- super long product name
- non int quantity
- sql injection in product name
- create an order with quantity as 0
- create an order with quantity as -10
### get order
- get the order of a soft-deleted account
- get orders from other users
### update order
- update order of a soft-deleted account
- update orders from other users
- update quantity to 0
- update quantity to -10
- update status to an integer, e.g. 2
- update status to "deleted"
### delete order
- delete other's orders
- delete an order from soft-deleted accounts
- delete a cancelled order
## API, for the holdout tasks (phase 3B)
- change the password: answered with 200 but not saved
- list orders after cancelling one: the cancelled order is missing
- update quantity out of range: rejected with 422 but saved
- register with a single quote in nickname
- delete an account without a token
