Feature: Another picture for one slide, inside the editor
  A person gives a slide a picture that exists already, or sends one. Only that slide
  changes, and it can be undone.

  Scenario: A replaced picture is chosen again
    Given a carousel whose picture of slide 3 was replaced
    When a person chooses the earlier one for slide 3
    Then the drawing shows it on slide 3 in both languages
    And the other slides are drawn as before

  Scenario: The original picture comes back
    Given a slide with a chosen picture
    When a person takes the choice away
    Then the slide shows its own picture
    And the carousel is not told as changed

  Scenario: A picture of another carousel
    Given two carousels of one company
    When a person chooses a picture of the other one
    Then this carousel keeps its own copy

  Scenario: A picture of another company
    Given a carousel of another company
    When a person asks for its pictures
    Then they are not in the list
    And choosing one by its address is refused

  Scenario: The person's own photos
    Given a photo in the library of a person
    When they look for a picture for a personal carousel
    Then the photo is there and can be chosen
    And it is not offered for a company's carousel

  Scenario: A picture is sent
    When a person sends a PNG for a slide
    Then it is kept without its hidden data
    And a file that is not a picture is refused

  Scenario: A look that names a picture the carousel does not keep
    When it is saved
    Then it is refused and the slides stay

  Scenario: A colour is put over a chosen picture
    Given a slide with a chosen picture
    When a person puts a gradient there and then the picture again
    Then the chosen picture is back

  Scenario: The final files of a slide with a chosen picture
    Given a slide whose own picture was never made
    When it has a chosen picture
    Then its files count as complete
    And they do not when the chosen picture is gone

  Scenario: Something else in the folder of the pictures
    When a person asks for a file that is not a picture of a slide
    Then it is refused

  Scenario: Many carousels
    Given more carousels than one answer holds
    When a person asks for more
    Then the next ones come and none comes twice
