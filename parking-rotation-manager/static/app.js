// Parking Rotation Manager - Frontend JavaScript

class ParkingRotationApp {
    constructor() {
        this.currentRotation = null;
        this.currentRotationId = null;
        this.userLocation = null;
        this.map = null;
        this.markers = [];
        this.polylines = [];
        this.currentMapStep = 0;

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

        // Map navigation buttons
        document.getElementById('map-prev-btn').addEventListener('click', () => this.previousMapStep());
        document.getElementById('map-next-btn').addEventListener('click', () => this.nextMapStep());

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

        // Show results FIRST (so map container is visible)
        resultsDiv.style.display = 'block';

        // THEN initialize map (container is now visible with proper dimensions)
        this.initializeMap();
        this.renderRotationOnMap(data.rotation);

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

    // ========== MAP METHODS ==========

    initializeMap() {
        // If map already exists, remove it
        if (this.map) {
            this.map.remove();
        }

        // Create map centered on user's location
        const center = this.userLocation ?
            [this.userLocation.latitude, this.userLocation.longitude] :
            [42.3736, -71.1191]; // Default to HBS area

        this.map = L.map('map').setView(center, 15);

        // Add OpenStreetMap tiles
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
            maxZoom: 19
        }).addTo(this.map);

        // Reset map step
        this.currentMapStep = 0;
    }

    renderRotationOnMap(rotation) {
        // Clear existing markers and polylines
        this.markers.forEach(marker => marker.remove());
        this.polylines.forEach(line => line.remove());
        this.markers = [];
        this.polylines = [];

        if (!rotation || rotation.length === 0) return;

        // Render all steps on map
        rotation.forEach((entry, index) => {
            if (entry.latitude && entry.longitude) {
                this.addMarkerForStep(entry, index);
            }
        });

        // Update map view for first step
        this.updateMapView();
    }

    addMarkerForStep(entry, index) {
        if (!entry.latitude || !entry.longitude) return;

        // Calculate offset for side of street
        const offset = this.calculateSideOffset(entry.latitude, entry.longitude, entry.side);
        const position = [entry.latitude + offset.lat, entry.longitude + offset.lng];

        // Determine marker color based on step
        let color;
        if (index === 0) {
            color = '#28a745'; // Green for current
        } else if (index === 1) {
            color = '#ffc107'; // Yellow for next
        } else {
            color = '#667eea'; // Purple for future
        }

        // Create numbered icon
        const icon = L.divIcon({
            className: 'custom-marker',
            html: `<div style="background-color: ${color}; color: white; width: 30px; height: 30px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: bold; border: 2px solid white; box-shadow: 0 2px 5px rgba(0,0,0,0.3);">${index + 1}</div>`,
            iconSize: [30, 30],
            iconAnchor: [15, 15]
        });

        // Create marker
        const marker = L.marker(position, { icon: icon }).addTo(this.map);

        // Create popup content
        const parkUntil = new Date(entry.park_until);
        const date = new Date(entry.date);
        const popupContent = `
            <div class="popup-title">${entry.street_name}</div>
            <div class="popup-detail"><strong>Side:</strong> ${entry.side || 'Either'}</div>
            <div class="popup-detail"><strong>Start:</strong> ${date.toLocaleDateString()}</div>
            <div class="popup-detail"><strong>Park until:</strong> ${parkUntil.toLocaleString('en-US', {
                month: 'short',
                day: 'numeric',
                hour: 'numeric',
                minute: '2-digit',
                hour12: true
            })}</div>
            ${entry.reason ? `<div class="popup-detail"><strong>Reason:</strong> ${entry.reason}</div>` : ''}
        `;

        marker.bindPopup(popupContent);

        // Store marker
        this.markers.push(marker);

        // Draw line to next location if not last
        if (index < this.currentRotation.length - 1) {
            const nextEntry = this.currentRotation[index + 1];
            if (nextEntry.latitude && nextEntry.longitude) {
                const nextOffset = this.calculateSideOffset(nextEntry.latitude, nextEntry.longitude, nextEntry.side);
                const nextPosition = [nextEntry.latitude + nextOffset.lat, nextEntry.longitude + nextOffset.lng];

                const polyline = L.polyline([position, nextPosition], {
                    color: index === 0 ? '#ffc107' : '#cccccc',
                    weight: index === 0 ? 4 : 2,
                    opacity: index === 0 ? 0.8 : 0.4,
                    dashArray: '10, 5'
                }).addTo(this.map);

                this.polylines.push(polyline);
            }
        }
    }

    calculateSideOffset(lat, lng, side) {
        // Calculate a small offset based on side of street
        // This is approximate - in a production app, you'd use actual street geometry
        const offsetAmount = 0.0001; // About 11 meters

        const offsets = {
            'North': { lat: offsetAmount, lng: 0 },
            'South': { lat: -offsetAmount, lng: 0 },
            'East': { lat: 0, lng: offsetAmount },
            'West': { lat: 0, lng: -offsetAmount },
            'Northeast': { lat: offsetAmount / 2, lng: offsetAmount / 2 },
            'Northwest': { lat: offsetAmount / 2, lng: -offsetAmount / 2 },
            'Southeast': { lat: -offsetAmount / 2, lng: offsetAmount / 2 },
            'Southwest': { lat: -offsetAmount / 2, lng: -offsetAmount / 2 }
        };

        return offsets[side] || { lat: 0, lng: 0 };
    }

    updateMapView() {
        if (!this.currentRotation || this.currentRotation.length === 0) return;

        const currentEntry = this.currentRotation[this.currentMapStep];

        // Update step info
        document.getElementById('map-step-info').textContent =
            `Step ${this.currentMapStep + 1} of ${this.currentRotation.length}`;

        // Update current step details
        const date = new Date(currentEntry.date);
        const parkUntil = new Date(currentEntry.park_until);

        document.getElementById('current-step-title').textContent =
            `${currentEntry.street_name} ${currentEntry.side ? `(${currentEntry.side} side)` : ''}`;

        document.getElementById('current-step-details').innerHTML = `
            <strong>Date:</strong> ${date.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}<br>
            <strong>Park until:</strong> ${parkUntil.toLocaleString('en-US', {
                weekday: 'short',
                month: 'short',
                day: 'numeric',
                hour: 'numeric',
                minute: '2-digit',
                hour12: true
            })}<br>
            ${currentEntry.reason ? `<strong>Reason:</strong> ${currentEntry.reason}<br>` : ''}
            <strong>Instructions:</strong> ${currentEntry.instructions}
        `;

        // Update button states
        document.getElementById('map-prev-btn').disabled = this.currentMapStep === 0;
        document.getElementById('map-next-btn').disabled = this.currentMapStep === this.currentRotation.length - 1;

        // Center map on current location
        if (currentEntry.latitude && currentEntry.longitude) {
            const offset = this.calculateSideOffset(currentEntry.latitude, currentEntry.longitude, currentEntry.side);
            this.map.setView([currentEntry.latitude + offset.lat, currentEntry.longitude + offset.lng], 16);

            // Open popup for current marker
            if (this.markers[this.currentMapStep]) {
                this.markers[this.currentMapStep].openPopup();
            }
        }

        // Update polyline styles to highlight current step
        this.updatePolylineStyles();
    }

    updatePolylineStyles() {
        // Reset all polylines to default style
        this.polylines.forEach((line, index) => {
            line.setStyle({
                color: '#cccccc',
                weight: 2,
                opacity: 0.4
            });
        });

        // Highlight the line from current step to next
        if (this.currentMapStep < this.polylines.length) {
            this.polylines[this.currentMapStep].setStyle({
                color: '#ffc107',
                weight: 4,
                opacity: 0.8
            });
        }
    }

    previousMapStep() {
        if (this.currentMapStep > 0) {
            this.currentMapStep--;
            this.updateMapView();
        }
    }

    nextMapStep() {
        if (this.currentMapStep < this.currentRotation.length - 1) {
            this.currentMapStep++;
            this.updateMapView();
        }
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new ParkingRotationApp();
});
