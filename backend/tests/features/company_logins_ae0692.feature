Feature: A company's own users

  An administrator creates a user for one company. That user signs in and works in the
  company's studio: its carousels, its rules, its design. Nothing else of the installation
  answers them, and the company never changes.

  Scenario: Creating a company's user
    Given an administrator on an installation that serves a test company
    When the administrator creates a user for that company
    Then the user signs in and the studio is the company's

  Scenario: A company that is not served
    When the administrator creates a user for a company the installation does not serve
    Then it is refused and no user is created

  Scenario: A company's user is never an administrator
    When a company's user is created as, or made, an administrator
    Then it is refused

  Scenario: Colleagues share the company's carousels
    Given two users of one company
    When one creates a carousel
    Then the other lists it, sees it on the board and opens it, and cannot delete it

  Scenario: Another company's carousel
    Given carousels of the owner and of a second company
    When a company's user lists carousels or uses the id of one of those
    Then it is never listed and every route answers as if it did not exist

  Scenario: Everything else is closed
    When a company's user asks for any path outside the company studio
    Then it is refused, also for a path added later

  Scenario: Choosing another company
    When a company's user brings a company choice in a cookie
    Then the user still works in their own company

  Scenario: The company is no longer served
    Given the installation stops serving the company
    When its user asks for the studio
    Then it is refused, and the owner's studio never answers instead

  Scenario: A session that does not name the company
    Given a token of a company's user without the company
    When it is used
    Then it is refused like an expired one

  Scenario: The installation's own users
    Given an editor of the installation itself
    When the editor lists or opens carousels
    Then it is as before, and a company's carousel stays closed

  Scenario: An unusual sign-in header
    Given a company's user with a valid session
    When the header has extra spaces, a tab or another blank character
    Then every path answers as it does with the usual header

  Scenario: A request the company gate did not bind
    Given a company's user whose request passed the gate without its company
    When it asks for anything but the account
    Then it is refused and the owner's studio never answers

  Scenario: The best times to post
    Given a company's carousel
    When its user asks for the recommended times
    Then it is refused, because they come from the owner's audience

  Scenario: A reviewer from elsewhere
    When a company's user names one of the owner's people as reviewer, or the owner names a company's user
    Then the answer is that of an unknown id

  Scenario: Whether something of the owner exists
    When a company's user asks about a blog post or a photo of the owner
    Then the answer is that of an unknown id

  Scenario: Another layout for someone else's carousel
    Given an editor of the installation
    When the editor changes the layout of a carousel that is not theirs
    Then it is refused
