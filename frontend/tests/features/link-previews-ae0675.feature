@AE-0675 @frontend @public
Feature: Link previews and search entries of the commercial pages
  A shared link describes the consultancy in the page's language, and search
  engines find one address for each page.

  Scenario Outline: Shared page
    Given a link to <page> read in <language>
    When it is shared
    Then the preview shows that page's own title and description in <language>
    And the image is 1200 by 630 pixels with a line in <language>
    Examples:
      | page         | language   |
      | the homepage | English    |
      | the homepage | Portuguese |
      | /partners    | English    |
      | /partners    | Portuguese |
      | /book        | English    |
      | /book        | Portuguese |
      | /privacy     | English    |
      | /privacidade | Portuguese |

  Scenario: No page is presented as a chatbot
    When the title and description of a commercial page are read
    Then they do not mention a chat or an assistant that knows everything
    And neither does the description of a page without its own

  Scenario: The old mock-up is gone
    When "/redesign.html" is opened
    Then the not-found page answers 404
    And the "Back" link of the old carousel pages leads to the carousels

  Scenario: The policies keep their own language
    Given a visitor reading in Portuguese
    When "/privacy" is shared
    Then its preview is in English

  Scenario: Canonical URL
    Given a commercial page opened with a service and a language
    When its canonical URL is read
    Then it has neither

  Scenario: The new pages are in the sitemap
    Given the personal deployment
    When its sitemap is requested
    Then the partner page, the booking page and both privacy policies are listed

  Scenario: The empty blog stays in the sitemap
    Given no published blog post
    When the sitemap is requested
    Then the blog list is there and no post is

  Scenario: Company deployment
    Given a deployment that serves a company profile
    When its sitemap or a preview image is requested
    Then neither is found
    And robots.txt keeps search engines out
