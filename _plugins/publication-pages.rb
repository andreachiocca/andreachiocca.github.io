# One indexable page per bibliography entry, /publications/<key>/, rendered by
# _layouts/publication.html with the citation_* tags of _includes/citation_metadata.html.
# English only: titles and abstracts are in English, so an Italian copy would be a duplicate.
require 'jekyll/scholar'

module Jekyll
  class PublicationPages < Generator
    include Scholar::Utilities

    safe true
    priority :low

    attr_reader :config

    # Shorten to a search snippet without cutting a word.
    def self.snippet(text, limit = 157)
      text = text.gsub(/<[^>]+>/, '').gsub(/\s+/, ' ').strip
      text.length <= limit ? text : text[0, limit].sub(/[\s,;:.]*\s\S*\z/, '') + '…'
    end

    def generate(site)
      @site = site
      @config = Scholar.defaults.merge(site.config['scholar'] || {})
      entries.each do |bibtex|
        entry = liquidify(bibtex)
        page = PageWithoutAFile.new(site, site.source, "publications/#{entry['key']}", 'index.html')
        venue = entry['journal'] || entry['booktitle'] || entry['school']
        names = entry['author_array'].map { |author| "#{author['first']} #{author['last']}" }.join(', ')
        summary = entry['abstract'] || "#{entry['title']}. #{names}. #{venue}, #{entry['year']}."
        page.data.merge!(
          'layout' => 'publication', 'lang' => 'en', 'translation_key' => 'publication',
          'title' => entry['title'].gsub(/<[^>]+>/, ''), 'description' => self.class.snippet(summary),
          'venue' => venue, 'entry' => entry
        )
        site.pages << page
      end
    end
  end
end
