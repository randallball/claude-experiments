// Parking Rotation Manager - Frontend JavaScript

class ParkingRotationApp {
    constructor() {
        this.currentRotation = null;
        this.currentRotationId = null;
        this.userLocation = null;

        this.init();
    }

    init() {
        // Check calendar connection status on load
        this.checkCalendarStatus();

        // Check if redirected from OAuth
        const urlParams = new URLSearchParams(window.location.search);
        if (urlParams.get('calendar_connected') === 'true') {
            this.showMessage('success', 'Google Calendar connected successfully!');
            this.checkCalendarStatus();
            // Clean up URL
            window.history.replaceState({}, document.title, window.location.pathname);
        }

        // Event Listeners
        document.getElementById('connect-calendar-btn').addEventListener('click', () => this.connectCalendar());
        document.getElementById('generate-btn').addEventListener('click', () => this.generateRotation());
        document.getElementById('approve-btn').addEventListener('click', () => this.approveRotation());
        document.getElementById('regenerate-btn').addEventListener('click', () => this.regenerateRotation());
        document.getElementById('new-rotation-btn').addEventListener('click', () => this.resetForm());
        document.getElementById('dismiss-error-btn').addEventListener('click', () => this.dismissError());

        // Allow Enter key in address field
        document.getElementById('address-input').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.generateRotation();
            }
        });
    }

    async checkCalendarStatus() {
        try {
            const response = await fetch('/api/auth/status');
            const data = await response.json();

            const statusIcon = document.getElementById('status-icon');
            const statusText = document.getElementById('status-text');
            const connectBtn = document.getElementById('connect-calendar-btn');

            if (data.calendar_connected) {
                statusIcon.textContent = '✓';
                statusText.textContent = 'Google Calendar connected';
                statusIcon.className = 'status-connected';
                connectBtn.style.display = 'none';
            } else {
                statusIcon.textContent = '⚠️';
                statusText.textContent = 'Calendar not connected';
                statusIcon.className = 'status-disconnected';
                connectBtn.style.display = 'inline-block';
            }
        } catch (error) {
            console.error('Error checking calendar status:', error);
        }
    }

    async connectCalendar() {
        try {
            const response = await fetch('/api/auth/google');
            const data = await response.json();

            if (data.auth_url) {
                // Redirect to Google OAuth
                window.location.href = data.auth_url;
            } else {
                this.showError('Failed to initiate Google Calendar connection');
            }
        } catch (error) {
            this.showError('Error connecting to Google Calendar: ' + error.message);
        }
    }

    async generateRotation() {
        const address = document.getElementById('address-input').value.trim();
        const currentStreet = document.getElementById('current-street').value.trim();
        const days = parseInt(document.getElementById('days-ahead').value);

        if (!address) {
            this.showError('Please enter an address');
            return;
        }

        // Show loading
        document.getElementById('loading').style.display = 'block';
        document.getElementById('generate-btn').disabled = true;
        document.getElementById('rotation-results').style.display = 'none';
        document.getElementById('error-message').style.display = 'none';

        try {
            // Step 1: Geocode address
            const geocodeResponse = await fetch('/api/geocode', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ address })
            });

            if (!geocodeResponse.ok) {
                throw new Error('Address not found. Please try a different address.');
            }

            const locationData = await geocodeResponse.json();
            this.userLocation = locationData;

            // Step 2: Generate rotation
            const rotationResponse = await fetch('/api/rotation/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    address: locationData.address,
                    latitude: locationData.latitude,
                    longitude: locationData.longitude,
                    days: days,
                    current_street: currentStreet
                })
            });

            if (!rotationResponse.ok) {
                const errorData = await rotationResponse.json();
                throw new Error(errorData.error || 'Failed to generate rotation');
            }

            const rotationData = await rotationResponse.json();
            this.currentRotation = rotationData.rotation;
            this.currentRotationId = rotationData.rotation_id;

            // Display rotation
            this.displayRotation(rotationData);

        } catch (error) {
            this.showError(error.message);
        } finally {
            document.getElementById('loading').style.display = 'none';
            document.getElementById('generate-btn').disabled = false;
        }
    }

    displayRotation(data) {
        const resultsDiv = document.getElementById('rotation-results');
        const summaryDiv = document.getElementById('rotation-summary');
        const timelineDiv = document.getElementById('rotation-timeline');

        // Summary
        summaryDiv.innerHTML = `
            <strong>✓ Rotation generated successfully!</strong><br>
            Found ${data.streets_analyzed} streets with parking rules near your location.<br>
            Generated ${data.rotation.length} parking moves over the selected period.
        `;

        // Timeline
        timelineDiv.innerHTML = '';
        data.rotation.forEach((entry, index) => {
            const item = this.createTimelineItem(entry, index);
            timelineDiv.appendChild(item);
        });

        resultsDiv.style.display = 'block';
        resultsDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    createTimelineItem(entry, index) {
        const div = document.createElement('div');
        div.className = 'timeline-item';

        const date = new Date(entry.date);
        const parkUntil = new Date(entry.park_until);

        let mapLink = '';
        if (entry.latitude && entry.longitude) {
            const mapsUrl = `https://www.google.com/maps/search/?api=1&query=${entry.latitude},${entry.longitude}`;
            mapLink = `<a href="${mapsUrl}" target="_blank" class="map-link">📍 View on Google Maps</a>`;
        }

        div.innerHTML = `
            <div class="timeline-date">
                ${date.toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}
            </div>
            <div class="timeline-location">
                🚗 ${entry.street_name} ${entry.side ? `(${entry.side} side)` : ''}
            </div>
            <div class="timeline-details">
                <strong>Park until:</strong> ${parkUntil.toLocaleString('en-US', {
                    weekday: 'short',
                    month: 'short',
                    day: 'numeric',
                    hour: 'numeric',
                    minute: '2-digit',
                    hour12: true
                })}
            </div>
            ${entry.reason ? `<span class="timeline-reason">${entry.reason}</span>` : ''}
            <div class="timeline-instructions">
                <strong>📝 Instructions:</strong><br>
                ${entry.instructions}
            </div>
            ${mapLink}
        `;

        return div;
    }

    async approveRotation() {
        if (!this.currentRotationId) {
            this.showError('No rotation to approve');
            return;
        }

        // Check if calendar is connected
        const statusResponse = await fetch('/api/auth/status');
        const statusData = await statusResponse.json();

        if (!statusData.calendar_connected) {
            this.showError('Please connect your Google Calendar first before approving the rotation.');
            return;
        }

        document.getElementById('approve-btn').disabled = true;
        document.getElementById('approve-btn').textContent = 'Adding to Calendar...';

        try {
            const response = await fetch(`/api/rotation/${this.currentRotationId}/approve`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Failed to approve rotation');
            }

            const data = await response.json();

            // Show success message
            this.showSuccess(data);

        } catch (error) {
            this.showError(error.message);
            document.getElementById('approve-btn').disabled = false;
            document.getElementById('approve-btn').textContent = '✓ Approve & Add to Calendar';
        }
    }

    showSuccess(data) {
        document.getElementById('rotation-results').style.display = 'none';
        const successDiv = document.getElementById('success-message');
        const eventsListDiv = document.getElementById('calendar-events-list');

        eventsListDiv.innerHTML = `
            <h3>📅 Calendar Events Created</h3>
            <p><strong>${data.events_created}</strong> events have been added to your Google Calendar.</p>
            <p>You'll receive reminder notifications before each parking move.</p>
        `;

        if (data.events && data.events.length > 0) {
            const eventsList = document.createElement('div');
            data.events.slice(0, 3).forEach(event => {
                const eventDiv = document.createElement('div');
                eventDiv.className = 'event-item';
                eventDiv.innerHTML = `
                    <strong>${event.rotation_entry.street_name}</strong><br>
                    ${new Date(event.rotation_entry.date).toLocaleDateString()}<br>
                    ${event.event_link ? `<a href="${event.event_link}" target="_blank">View in Calendar</a>` : ''}
                `;
                eventsList.appendChild(eventDiv);
            });
            eventsListDiv.appendChild(eventsList);

            if (data.events.length > 3) {
                const moreText = document.createElement('p');
                moreText.textContent = `... and ${data.events.length - 3} more events`;
                moreText.style.fontStyle = 'italic';
                eventsListDiv.appendChild(moreText);
            }
        }

        successDiv.style.display = 'block';
        successDiv.scrollIntoView({ behavior: 'smooth' });
    }

    regenerateRotation() {
        // Just trigger generation again with same parameters
        this.generateRotation();
    }

    resetForm() {
        document.getElementById('rotation-results').style.display = 'none';
        document.getElementById('success-message').style.display = 'none';
        document.getElementById('error-message').style.display = 'none';
        document.getElementById('address-input').focus();

        this.currentRotation = null;
        this.currentRotationId = null;
    }

    showError(message) {
        const errorDiv = document.getElementById('error-message');
        const errorText = document.getElementById('error-text');

        errorText.textContent = message;
        errorDiv.style.display = 'block';
        errorDiv.scrollIntoView({ behavior: 'smooth' });
    }

    dismissError() {
        document.getElementById('error-message').style.display = 'none';
    }

    showMessage(type, message) {
        // Simple message display (can be enhanced with a toast notification system)
        if (type === 'success') {
            alert('✓ ' + message);
        } else {
            alert(message);
        }
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new ParkingRotationApp();
});
