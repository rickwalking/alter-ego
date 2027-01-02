Feature: A company connects its Instagram and publishes from the review page

  Scenario: The way to the connection
    Given a person of a company
    Then the menu has the page of the Instagram connection, and the owner's own studio does not

  Scenario: The guide
    Given the company has no connection
    Then the page explains step by step where the token comes from, and that nobody else should get it

  Scenario: The account is shown before it is connected
    When a person pastes a token and has it checked
    Then the page names the account and asks whether to connect it
    And the token leaves the page once it is connected

  Scenario: A token that is refused
    When the server refuses the token
    Then the page says why in plain words, and another can be pasted

  Scenario: The connected account
    Given the company has a connection
    Then the page shows the account, who connected it and when, and never the token
    And the connection can be replaced, or removed after a question

  Scenario: Automatic publishing
    Given the company has a connection
    Then automatic publishing is off, and the page says what it does before it is turned on

  Scenario: A connection that needs attention
    Given the token was refused, will end soon or could not be renewed
    Then every page of the studio says so, with the way to the connection

  Scenario: A company that may not publish
    Given the rules of an insurer
    Then the pages say why nothing can be published yet, and the files can be downloaded

  Scenario: Publish from the review page
    Given an approved carousel and a connection
    When a person publishes it
    Then the page shows that it is on its way, and then the link of the post

  Scenario: Plan from the review page
    Given an approved carousel and a connection
    When a person chooses a day and a time
    Then the page shows when it goes out, and it can be moved or cancelled

  Scenario: What is in the way on the review page
    Given the company has no connection, or the carousel was made before publishing was possible
    Then the page says so in plain words and offers the next step or the download

  Scenario: A post that failed
    Given the last attempt failed
    Then the page says why and offers to try again only where that can help

  Scenario: The wording about documents
    Given a person of a company opens the knowledge base
    Then the page says that parts of the documents go to the AI service that writes the texts
    And asks not to send customers' personal data
