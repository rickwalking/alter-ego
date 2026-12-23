Feature: Business profile registry
  Each deployment speaks for exactly one business. The profile is validated data
  that ships with the release, and nothing in a request can choose another one.

  Scenario: The deployment serves one profile
    Given a deployment configured with seguros-de-vida
    When a signed-in user asks for the business profile
    Then only seguros-de-vida is returned, without internal prompt text

  Scenario: A request cannot choose the profile
    Given a deployment with no profile configured
    When a signed-in user sends another profile key with the request
    Then the pedro profile is returned

  Scenario: An anonymous visitor cannot read the profile
    When a visitor who is not signed in asks for the business profile
    Then the request fails with 401

  Scenario: A missing key means the personal profile
    Given a carousel row with no business profile key
    When its profile is resolved
    Then the pedro profile is returned

  Scenario: Production compose passes the profile key on
    Given the production compose file
    Then the backend and the generation worker both receive BUSINESS_PROFILE_KEY

  Scenario: An unknown key never becomes another profile
    Given a deployment configured with a key that does not exist
    When the application starts
    Then startup fails and names the key

  Scenario: An invalid profile stops startup
    Given a beta profile that references a template that does not exist
    When the application starts
    Then startup fails and names the file and the field

  Scenario: The insurance profile is served without the draft switch
    Given a deployment that serves the insurance profile
    When the application starts
    Then the profile is served, and it cannot publish

  Scenario: Production never serves a draft
    Given a production deployment configured with a draft profile
    When the application starts
    Then startup fails even when drafts are allowed

  Scenario: A profile file with a bad field is refused
    Given a profile file with an unknown field, a bad color, a bad URL or a missing field
    When the profile is loaded
    Then loading fails and names the field

  Scenario: A profile file with a credential is refused
    Given a profile file where a value looks like a credential
    When the profile is loaded
    Then loading fails, names the field and does not repeat the value

  Scenario: The personal profile equals today's constants
    When the pedro profile is loaded
    Then its identity, modes and CTA sentences equal the constants in the code
