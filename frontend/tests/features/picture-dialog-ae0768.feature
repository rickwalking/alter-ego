Feature: Look through many pictures in the editor
  The dialog of the pictures is large on a desktop, and holds the covers generated for
  earlier carousels.

  Scenario: The generated covers
    Given covers generated for earlier carousels
    When a person looks in "Capas geradas" and asks for more
    Then all of them stand together under one name
    And the chosen one goes on this slide only

  Scenario: No cover was generated yet
    When a person looks in "Capas geradas"
    Then the page says that none is there

  Scenario: The pictures are on their way
    When a place takes a while to answer
    Then empty pictures stand where the real ones will come

  Scenario: A dialog to look through
    Given a dialog with many pictures
    Then it is large, and its title and "Fechar" stay while the pictures move
    And the other dialogs keep their size
