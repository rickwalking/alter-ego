Feature: Publish a carousel on LinkedIn from the review page
  As a person with a LinkedIn profile
  I want to post the approved carousel from here
  So that I do not download, copy and attach it by hand

  Scenario: LinkedIn is not set up
    Then only the three steps by hand show

  Scenario: The carousel is not approved
    Then only the three steps by hand show

  Scenario: No profile is connected
    Then the page offers to connect one and keeps the steps by hand
    And the press leads to LinkedIn and remembers this page

  Scenario: LinkedIn's address is another site
    Then the browser stays where it is and the page says that it failed

  Scenario: The text is shown before it is posted
    When the person presses "Publicar"
    Then the page shows the profile, the language and the text, and nothing is sent
    And only the second press sends the text that was shown, once

  Scenario: A post is scheduled
    Then the page shows the profile, the language and the text
    When the person picks a time
    Then that time is sent with the text and the language

  Scenario: A scheduled post is cancelled, also after the connection ended
    Then the page offers to cancel it in both cases

  Scenario: The post is on LinkedIn
    Then the page links to it and offers no second press

  Scenario: LinkedIn refuses the post
    Then the page says why, and offers another try

  Scenario: Nobody knows whether it was posted
    Then the page leads to the profile first
    And another try says that the person looked

  Scenario: The connection ends soon or ended
    Then the page says so and offers to connect again
    And without a valid connection nothing can be posted

  Scenario: The server refuses a press
    Then the page says why in plain words

  Scenario: A person comes back from LinkedIn
    Then the code is handed over once and leaves the address bar
    And the page names the profile and leads back to the carousel

  Scenario: A person said no on LinkedIn
    Then nothing is sent and the page says that nothing was connected

  Scenario: The return no longer counts
    Then the page says so and leads back

  Scenario: The return page needs no session cookie to open
    Then the guard lets it through

  Scenario: A scheduled post failed while nobody looked
    Then the notice is in the language of the page
