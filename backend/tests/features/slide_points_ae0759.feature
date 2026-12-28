Feature: The points of a slide

  Scenario: A new point with an icon
    Given a slide with a list of points
    When a person adds a point with an icon and writes it in both languages
    Then the slide is drawn with it in both languages
    And the files are made with it

  Scenario: Points change places
    Given a slide with a list of points
    When a person puts the last point first
    Then every point keeps its words and its icon, to the letter

  Scenario: A point is taken out
    Given a slide with a list of points
    When a person takes one out, or all of them
    Then the slide is drawn without them

  Scenario: Another icon
    Given a slide with a list of points
    When a person chooses another icon for one of them
    Then only that icon changes, in both languages

  Scenario: A point without a text
    Given a slide with a new point that is empty, or written in one language only
    When it is checked
    Then the slide is held, and the missing text is named

  Scenario: A list with missing points
    Given a summary without points, or with a point missing in English
    When it is opened in the editor
    Then the points can be added and the missing text written

  Scenario: What cannot be a point
    Given a slide with a list of points
    When a list the slide does not have, an unknown icon or too many points are sent
    Then the change is refused

  Scenario: Work kept before points could change
    Given a draft and a version saved without the points of a slide
    When they are opened
    Then the slide has the points of the carousel
    And a slide nobody changed is still unchanged

  Scenario: An earlier version with other points
    Given a slide whose points were changed
    When a person opens the version before that
    Then it has the points it had then

  Scenario: A label belongs to its point
    Given a slide whose points have a handwritten label each
    When a person moves or takes out a point, or opens an earlier version
    Then every label is still beside the point it names, in both languages

  Scenario: The label of a new point
    Given a slide whose points have a handwritten label each
    When a person adds a point and writes no label
    Then its label is empty, not a number between words
    And a person can write one in both languages

  Scenario: What a label can say
    Given a slide whose points have a handwritten label each
    When a label is too long, in one language only or breaks a claim rule
    Then the slide is held

  Scenario: Labels nobody changed
    Given a slide whose points have a handwritten label each
    When a person changes something else, or nothing
    Then the labels are stored and drawn as they were
