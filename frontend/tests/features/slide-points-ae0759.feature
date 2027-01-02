Feature: The points of a slide in the editor

  Scenario: Adding a point
    Given a slide with a list of points
    When a person adds one
    Then its text opens, and the point is saved in both languages with an icon
    And no more can be added than the slide shows

  Scenario: Moving a point
    Given a point with styled words, a size and an icon
    When a person moves it up or down
    Then all of that goes along, in both languages
    And one undo puts it back

  Scenario: Deleting a point
    Given a slide with a list of points
    When a person deletes one
    Then the ones after it move up, and one undo brings it back

  Scenario: Choosing an icon
    Given a slide that shows an icon beside each point
    When a person picks another
    Then only that point has it

  Scenario: A template without icons
    Given a slide that shows no icons
    When its points are changed
    Then no icon is offered

  Scenario: A summary without points
    Given a list without a single point
    When the slide is opened
    Then a point can be added

  Scenario: Published texts
    Given a carousel whose texts are published
    When its points are opened
    Then they cannot be added, moved or deleted

  Scenario: Someone else saved first
    Given a slide whose points were changed here and there
    When a person keeps their own changes
    Then the slide is the one made here

  Scenario: A handwritten label
    Given a slide that shows a handwritten label beside each point
    When its points are moved, deleted and added
    Then every label stays with its point, and a new one starts without
    And a person can write it, and sees when it is too long

  Scenario: A point that waits for its other language
    Given a point that was added and written in one language
    When a person adds a point in the other language
    Then the point that waits there opens, and there is no second one
    And the page says that a point belongs to both languages
