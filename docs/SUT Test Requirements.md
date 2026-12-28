# SUT Test Requirements
## APIs
### account
- POST /accounts
  - register successfully with valid parameters
  - email is required
    - No `email` field in the request body
  - The email address should have local part, `@` and the domain.
    - The `email` with no local part
    - The `email` with no `@`
    - The `email` with no domain
  - the domain should follow the valid format.
    - The `email` like `example@ab`
  - The email couldn't be a duplicated one, which has been registered already
    - Register with `duplicate@example.com` successfully first. Then try to register with the same email address
  - The length of the email address should be no more than 254 characters
    - The length is 254 characters
    - The length is 255 characters
  - password is required
    - No `password` field in the request body
  - The length of the password should be between 8 and 64 characters
    - 7 characters
    - 8 characters
    - 10 characters
    - 64 characters
    - 65 characters
  - The request only accept email, password and nickname.
    - Requst with an additional field called `phone`
  - The response should not contain password.
  - nickname should be a string or null
    - empty string
    - null
    - 1 character
    - 32 characters
    - 33 characters
    - int
- PATCH /accounts/{id}
  - id is required
  - id should be a valid one
    - The id of an active account
    - The id belongs to no active account
    - The id of a deleted account
  - The request body is required
    - Request with no request body
    - Request with only password in the body
    - Request with only nickname in the body
  - nickname should be a string or null
    - empty string
    - null
    - 1 character
    - 32 characters
    - 33 characters
    - int
  - The length of the password should be between 8 and 64 characters
    - 7 characters
    - 8 characters
    - 10 characters
    - 64 characters
    - 65 characters
  - The request body only accept password and nickname.
    - Requst with an additional field called `phone`
  - Users can only update their own account info.
    - Update the account id with other user's valid access token
  - The request should have valid access token
    - token is invalid
    - token is revoked(the related account is deleted)
- DELETE /accounts/{id}
  - id is required
  - id should be a valid one
    - The id of an active account
    - The id belongs to no active account
    - The id of a deleted account
  - Users can only delete their own account.
    - Delete the account id with other user's valid access token
  - The request should have valid access token
    - token is invalid
    - token is revoked(the related account is deleted)
- POST /auth/login
### order
- GET /orders
- POST /orders
- GET /order/{id}
- PATCH /order/{id}
- DELETE /order/{id}
## Scenarios
### Can login successfully after a successful registration
### If it failed to register, the account can't be used to login.
### Can login successfully after changing the password successfully
### If it failed to change the password, the original one should be valid.
## Business Invariant
### Users can only modify the info of their own accounts
### An account can only be soft-deleted. And the email address of a deleted account couldn't be registered again.
### A deleted account can't login or view/modify/create/delete anything in the system
### Users can only list/see/modify/delete their own orders
### If an order is deleted, it is hard-deleted.
