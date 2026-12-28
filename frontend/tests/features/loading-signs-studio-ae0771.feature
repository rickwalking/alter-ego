Feature: Loading signs on the studio screens
  As the owner of the studio
  I want every screen and button to show that it is working
  So that I never look at an empty page or press a button twice

  Scenario: The first load shows the shape of the content
    Given a studio screen whose data has not arrived
    When I open it
    Then I see grey shapes in the place and size of the real content
    And I do not see the empty message or a lone spinner

  Scenario: A refresh keeps the content on the screen
    Given a screen that already shows its content
    When it loads again
    Then the old content stays visible
    And a small sign says that it is updating

  Scenario: A failed load is not a loading sign
    Given a screen whose data cannot be read
    When the answer arrives
    Then the grey shapes go away
    And I see the error

  Scenario: A failed refresh keeps the content and says so
    Given a screen that already shows its content
    When loading it again fails
    Then the old content stays visible
    And I see the error

  Scenario: An empty list is not a loading sign
    Given a screen with nothing to list
    When the answer arrives
    Then the grey shapes go away
    And I see the empty message

  Scenario: A button shows its work at once
    Given a button that starts work
    When I press it
    Then it shows a busy sign and cannot be pressed

  Scenario: Pressing twice sends one request
    Given a button that starts work
    When I press it twice before the answer
    Then only one request is sent

  Scenario: An error brings the button back
    Given a button whose work fails
    When the answer arrives
    Then the button can be pressed again
    And I see the error

  Scenario: Only the pressed button looks busy
    Given a group of buttons that share one task
    When I press one of them
    Then only that button shows the busy sign
    And the others cannot be pressed

  Scenario: Screen readers hear one sentence
    Given a screen that is loading
    Then a status text says what is loading
    And the grey shapes are hidden from screen readers

  Scenario: Nothing moves for people who ask for less motion
    Given the system asks for reduced motion
    When a screen is loading
    Then the grey shapes stand still

  Scenario: An unknown carousel or post still answers 404
    Given a page whose address is checked on the server
    Then no loading page wraps that check

  Scenario: Only a missing carousel is called missing
    Given a carousel page whose request fails
    When the server answers that the carousel does not exist
    Then I read that it was not found
    But after any other failure I read that it could not be loaded
    And I can try again

  Scenario: A failed refresh keeps the content
    Given an open carousel
    When reading it again fails without saying that it is gone
    Then the carousel stays on the screen

  Scenario: The conversations cannot be read
    Given the chat, or its next page of conversations, cannot be read
    When the answer arrives
    Then the side column says so and offers to try again
    And the conversations it already has stay

  Scenario: The choices of the form cannot be read
    Given the personas or the rubrics cannot be read
    When I open the create form
    Then the form says so next to the select and offers to try again
    And I can still start a carousel

  Scenario: The versions cannot be read
    Given a post whose versions cannot be read
    When I open its editor
    Then the version list says so and offers to try again
    And it does not say that there are no versions

  Scenario: Every error page has its words
    Given the error pages of the studio
    Then each has a title, a text and a button in both languages
