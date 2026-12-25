Feature: The studio has an address of its own (AE-0697)

  Background:
    Given the personal installation, which serves a company and has a studio address

  Scenario: A visitor of the studio address
    When someone who is not signed in opens any page there
    Then they are led to sign in, on a page without the owner's name, theme or links

  Scenario: The owner's site is not there
    When someone opens a page or a file of the owner's site on the studio address
    Then the page leads to the studio and the file is not found

  Scenario: A company's user signs in
    When a company's user opens the studio address
    Then they work in their company's studio

  Scenario: Anyone else who is signed in
    When an administrator or an editor of the owner opens the studio address
    Then they are refused and can sign in as another user

  Scenario: The owner's address
    When the same pages are opened on the owner's address
    Then they answer as before

  Scenario: No studio address
    Given no studio address is set
    Then every address answers as before

  Scenario: Search engines
    When a search engine asks what it may read on the studio address
    Then the answer is nothing
