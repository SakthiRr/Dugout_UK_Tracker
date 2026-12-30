#!/usr/bin/env ruby
# ODEON public guest-token + Vista API diagnostic.
# Never prints or stores the guest token; no account credentials or booking actions.
require "json"
require "date"
require "time"
require "odeon_uk"

report = {
  report_type: "odeon_guest_auth_probe",
  captured_at: Time.now.utc.iso8601,
  credentials_used: false,
  token_value_logged: false,
  booking_actions: false
}

begin
  OdeonUk.acquire_token!
  report[:guest_token_acquired] = true

  cinemas = OdeonUk::Cinema.all
  report[:sites_returned] = cinemas.length
  report[:sample_sites] = cinemas.first(5).map do |cinema|
    { id: cinema.id, name: cinema.name }
  end

  if cinemas.empty?
    raise "Vista returned no UK sites"
  end

  # A single site's current business date is enough to validate authenticated
  # showtime access without generating a large request burst.
  cinema = cinemas.first
  date = Date.today
  performances = OdeonUk::Performance.at(
    cinema.id,
    from: date,
    to: date
  )
  report[:showtime_probe] = {
    site_id: cinema.id,
    site_name: cinema.name,
    business_date: date.iso8601,
    showtimes_returned: performances.length,
    sample_showtimes: performances.first(5).map do |performance|
      {
        film_name: performance.film_name,
        starts_at: performance.starting_at&.iso8601,
        dimension: performance.dimension,
        variants: performance.variant,
        language: performance.language,
        booking_url: performance.booking_url
      }
    end
  }
rescue => error
  report[:guest_token_acquired] = false unless report.key?(:guest_token_acquired)
  report[:error_class] = error.class.name
  report[:error] = error.message.to_s[0, 500]
  warn "ODEON_PROBE_ERROR: #{error.class}: #{error.message}"
  exit_code = 1
ensure
  puts JSON.pretty_generate(report)
end

exit(exit_code || 0)
