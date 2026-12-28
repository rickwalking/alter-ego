Feature: Move the parts of a slide by hand

  Scenario: Drag a text
    Given a text selected on the slide
    When a person drags its handle and lets go
    Then the text stays there, it is saved, and one undo brings it back

  Scenario: Line up with something
    Given a part near the middle of the slide or near the side of another text
    When it is dragged
    Then it snaps to that line

  Scenario: Move without dragging
    Given a selected text
    When a person presses the arrows beside the slide or on the handle
    Then the text moves a step, and it can go back to its place

  Scenario: A whole point moves
    Given a list with points
    When a person moves a text of a point
    Then the whole point moves
    And a point that changes its place in the list takes the move along

  Scenario: The label and the drawing
    Given a slide with a label, or a drawing of the template
    When a person clicks on it
    Then it can be moved like a text

  Scenario: Nothing to move
    Given a slide that takes no change
    When a text is selected
    Then there is no handle
