Feature: The browser keeps pictures, and small places ask for small ones (AE-0770)
  The addresses the pages use carry the version of the picture, so the browser does not
  fetch it again, and thumbnails do not load full slides.

  Scenario: A slide of the review carries the version of its file
    Given a carousel that names the version of each slide's picture
    When the review page builds its addresses
    Then each slide has the version of its own file in the shown language

  Scenario: A slide without a known version is asked for again
    Given a carousel that does not name a version for a slide
    When the review page builds its addresses
    Then the time of the carousel stands in its place

  Scenario: Thumbnails are small and the large slide is whole
    Given the review page
    When it shows the slides
    Then the thumbnails ask for the small copy
    And the large slide and the downloads ask for the whole picture

  Scenario: The slide rail of the editor asks for small pictures
    Given a drawing with pictures of slides and chosen ones
    When the rail shows it
    Then its pictures ask for the small copy and nothing else changes

  Scenario: Lists and libraries ask for small pictures
    Given pictures of this site and of another one
    When a list shows them
    Then those of this site ask for a small copy
    And those of another site keep their address

  Scenario: A public address keeps its version
    Given a public cover address with a language and a version
    When a public page uses it
    Then both stay

  Scenario: Built files stay a year and pages do not
    Given the two proxy configs
    When a built file, an optimized image and a page are served
    Then only the built file is kept for a year
    And the security headers are sent with it

  Scenario: The site's own header leaves built files alone
    Given the headers the site sets for its pages
    When a built file or an optimized image is asked for
    Then the rule for pages does not take it
