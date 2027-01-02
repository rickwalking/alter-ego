Feature: A company publishes its carousels on its own Instagram

  Every company brings a token of its own Meta app. It is checked, stored encrypted and
  never shown again. A company's approved carousel goes out through the connection of that
  company and through no other, never through the owner's.

  Scenario: The token is checked before anything is stored
    Given a person of a company who pastes a token
    When Instagram says which account it is for
    Then the name of the account is shown, and nothing is stored yet

  Scenario: The account is connected, replaced and disconnected
    Given the account that was shown
    When the person connects it, later another one, and then disconnects
    Then each time the page shows the present account, who connected it and when

  Scenario: Another account than the one shown
    Given the page showed one account
    When the token that is sent to connect is for another
    Then nothing is stored

  Scenario: A token that cannot be used
    When the token is expired, lacks the permission to publish, is of a personal account or of another kind, or Instagram does not answer
    Then the person reads which of these it is, and nothing is stored

  Scenario: The token is never given back
    When a token is checked, connected, refused or used
    Then it is in no answer, log line, error, event or address
    And what is stored cannot be read without the key

  Scenario: Who may connect
    When somebody without a session, or an editor of the owner who chose the company, asks
    Then they are refused, and the owner's own studio has no such connection

  Scenario: The connection of another company
    Given a company has a connection
    When a person of another company reads, replaces or removes the connection
    Then only their own is touched, whatever company the request names

  Scenario: A stored token moved to another company
    Given the sealed token of one company
    When it lies in the row of another
    Then it cannot be opened

  Scenario: No connection of its own
    Given the owner has an Instagram token and a company has none
    When the company asks to publish, or a post of it is due
    Then nothing is sent to Instagram, and the reason is that no account is connected

  Scenario: Each company publishes with its own connection
    Given two companies with a connection and the owner with one
    When a carousel of each company is published
    Then each goes to the account of its own company with its own token

  Scenario: A carousel of another studio
    When a company asks to publish a carousel of another company or of the owner
    Then the answer is the one for a carousel that does not exist

  Scenario: Only an approved carousel
    Given a carousel that is not approved, or whose approval was taken back before its time
    When it should be published
    Then it is refused and nothing is sent

  Scenario: A carousel made before publishing was possible
    Given a carousel whose stored profile does not allow publishing
    When the company asks to publish it
    Then it is refused with that reason

  Scenario: A company whose claims need a check
    Given a company with the rules of an insurer, listed or made in the studio
    When it asks to publish, to schedule or to turn automatic publishing on
    Then the server refuses with that reason, also with a connection and an approval

  Scenario: Publish now
    Given an approved carousel and a connection
    When a person publishes it
    Then it is posted once with its saved caption, and the page gets the link

  Scenario: Publish at a time
    Given an approved carousel and a connection
    When a person schedules it, moves it or cancels it
    Then it goes out at the last time that was set, and not at all when cancelled

  Scenario: A time that cannot be
    When the time is past or too far ahead
    Then it is refused

  Scenario: Publish automatically after the approval
    Given the company turned automatic publishing on
    When a carousel is approved
    Then it is published without another question
    And a carousel that was approved before stays where it is

  Scenario: Automatic publishing is off at first
    Given a connection
    When a carousel is approved
    Then nothing is published

  Scenario: The answer of Instagram is lost
    Given Instagram published the post but its answer did not arrive
    When the next attempt runs
    Then the post is found and not made again

  Scenario: The server stops while it publishes
    Given a post was being made when the server stopped
    When the server runs again
    Then the same post is finished, and there is one

  Scenario: Two at once
    When two workers or two clicks ask for the same carousel
    Then it is posted once

  Scenario: Instagram fails for a while
    When Instagram fails for a moment
    Then it is tried again later, three times at most, and then the person reads why

  Scenario: The limit of Instagram
    When the account has no post left for the day
    Then the person reads that, and when to try again

  Scenario: A token that stopped working
    When Instagram refuses the token while publishing or renewing
    Then the connection says so, and the company is asked to connect again

  Scenario: The pictures for Instagram
    Given a carousel of a company that is not public
    When it is being published
    Then its finished slides can be fetched at an address nobody can guess
    And not before, not after, and nothing else of the carousel

  Scenario: A token is renewed in time
    Given connections of two companies that are due
    When the renewal of one fails
    Then the other is renewed, and the first is told and tried again the next day

  Scenario: A renewal that comes too late
    Given the company connected another token while the old one was being renewed
    When the answer arrives
    Then the token of the company is the one it connected

  Scenario: The company is paused
    Given a post of the company is due
    When the owner has paused the company
    Then nothing is published

  Scenario: The owner's publishing
    When companies connect and publish
    Then the owner's token, posts, schedule and numbers are as before
