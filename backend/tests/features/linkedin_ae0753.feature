Feature: A carousel is published on LinkedIn
  A person publishes it as a document on the profile they connected.

  Scenario: A profile is connected
    Given a person who agreed at LinkedIn
    When they come back
    Then their company has the connection, with its name and its end
    And the token is stored encrypted and no log holds it

  Scenario: A return that is not theirs is refused
    Given a person on the way to LinkedIn
    When someone else, another company, an old or a used return comes back
    Then nothing is connected and LinkedIn is not asked

  Scenario: Without the permission to post nothing is connected
    Given a person who did not allow posting
    When they come back
    Then the page says that the permission is missing

  Scenario: Each company has its own connection
    Given a company with a connected profile
    When another company opens its carousel
    Then it sees no connection and may not post

  Scenario: Nothing goes out by itself
    Given a connected profile and an approved carousel
    When the worker runs and nobody pressed
    Then LinkedIn gets nothing

  Scenario: Publish now
    Given a connected profile and an approved carousel
    When a person publishes the text they see
    Then LinkedIn gets the document and the text of that language
    And the page leads to the post

  Scenario: Pressed twice
    Given a carousel that was just published or is on its way
    When it is published again
    Then the second press is refused and LinkedIn gets one post

  Scenario: Two senders at the same moment
    Given a post whose time has come
    When two processes take it
    Then one of them sends it

  Scenario: Scheduled
    Given a post set for a later time
    When its time comes
    Then the worker sends it once

  Scenario: Taken back
    Given a post set for a later time
    When the person takes it back
    Then it is not sent

  Scenario: A time that does not work
    Given a connected profile and an approved carousel
    When the time is past, too far or after the end of the connection
    Then the page says why

  Scenario: What may not be posted
    Given a carousel without approval, files, text or with a text that was not saved
    When a person publishes it
    Then the page says why and LinkedIn gets nothing

  Scenario: The carousel changed before its time
    Given a post set for a later time
    When the approval is gone at that time
    Then nothing is sent and the person gets a notice

  Scenario: LinkedIn refuses
    Given a connected profile and an approved carousel
    When LinkedIn refuses
    Then the page says why and the person may try again

  Scenario: The connection ended
    Given a connection LinkedIn no longer takes
    When a person publishes
    Then the page asks to connect again

  Scenario: The answer got lost
    Given LinkedIn was told to post and its answer never came
    When the person opens the page
    Then it asks them to look on LinkedIn first
    And only after they looked it may be tried again

  Scenario: The server stopped in between
    Given a sender that went away
    When its time is over
    Then a post LinkedIn was not told about may be tried again
    And any other asks the person to look first

  Scenario: The text arrives as it was written
    Given a text with characters LinkedIn reserves
    When it is sent
    Then they are escaped and the hashtags stay hashtags

  Scenario: LinkedIn is not set up
    Given a studio without the LinkedIn app
    When the page is opened
    Then it is not offered
